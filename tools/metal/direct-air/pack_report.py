"""Summarize an offline full-pack census and join prior gameplay evidence."""
import argparse
import csv
import json
import re
import struct
from collections import Counter, defaultdict
from pathlib import Path

from pack_census import COMPUTE, display_family

PHASES = ("graph", "air", "llvm", "metallib", "metal_pipeline", "abi")
SHADER_KINDS = {0: "Ps", 1: "Vs", 2: "Gs", 3: "Hs", 4: "Ds", 5: "Cs", 13: "Ms", 14: "As"}


def dxil_header_stage(path):
    if not path.is_file():
        return None
    blob = path.read_bytes()
    if len(blob) < 32 or not blob.startswith(b"DXBC"):
        return None
    parts = struct.unpack_from("<I", blob, 28)[0]
    if parts > (len(blob) - 32) // 4:
        return None
    for offset, in struct.iter_unpack("<I", blob[32:32 + parts * 4]):
        if offset + 20 <= len(blob) and blob[offset:offset + 4] == b"DXIL" and blob[offset + 16:offset + 20] == b"DXIL":
            return SHADER_KINDS.get(struct.unpack_from("<H", blob, offset + 10)[0])
    return None


def refine_inventory(rows, inventory):
    by_id = {row["id"]: row for row in rows}
    source_by_engine = defaultdict(set)
    packed_engines = defaultdict(set)
    with (inventory / "pack.tsv").open() as stream:
        for packed in csv.DictReader(stream, delimiter="\t"):
            if packed["fspx_blake3"]:
                packed_engines[packed["fspx_blake3"]].add(packed["engine"])
    for row in rows:
        names = row["names"]
        stages = {key.split(":", 1)[0] for source in row["sources"]
                  for key in source["programs"].split(",") if key}
        if names:
            row["family"] = display_family(names[0].split(":")[-1])
        if row["stage"] == "unknown" and row["kind"] == "container":
            stage = dxil_header_stage(inventory / "containers" / f"{row['id']}.cdxil")
            if stage and stage not in COMPUTE:
                row["stage"] = stage
                row["stage_evidence"] = "declared by the DXIL program header; no native body"
                for phase in PHASES:
                    row[phase] = dict(status="unsupported_stage", reason=f"{stage}: Direct AIR only supports compute")
        row["stages"] = sorted(stages or {row["stage"]})
        for source in row["sources"]:
            if source["engine"] and row["stage"] in COMPUTE:
                source_by_engine[source["engine"]].add(row["family"])
    for row in rows:
        if row["family"] == "Unnamed":
            families = sorted({by_id[key]["family"] for key in row.get("related_containers", []) if key in by_id} - {"Unnamed"})
            if not families and row["kind"] == "packed_variant":
                names = set().union(*(source_by_engine[key] for key in packed_engines[row["id"]])) - {"Unnamed"}
                if len(names) == 1:
                    families = sorted(names)
            if families:
                row["family"] = families[0] if len(families) == 1 else " / ".join(families)


def root_argument_check(row, air_sampler_offset=40):
    """Check the serialized root offsets used by the current AIR selectors."""
    signature, sampler_count = row["layout"].splitlines()
    params = re.findall(r"Param \{ kind: (.*?), register: (\d+), space: (\d+), visibility: All \}", signature)
    offsets = {}
    at = 0
    for kind, register, space in params:
        if kind.startswith("Constants"):
            size = int(re.search(r"dwords: (\d+)", kind)[1]) * 4
            offsets[("constants", int(register), int(space))] = at
            at += size
        else:
            at = (at + 7) & ~7
            offsets[(kind, int(register), int(space))] = at
            at += 8
    sampler_offset = (at + 7) & ~7
    defs = {}
    checked = set()
    failures = set()
    for line in Path(row["graph"]["path"]).read_text().splitlines():
        fields = line.split()
        if len(fields) < 3 or not fields[0].startswith(("c", "v")) or not fields[0][1:].isdigit():
            continue
        key, _, op, *values = fields
        defs[key] = (op, values)
        if op != "call" or values[0] != "dx.op.annotateHandle":
            continue
        _, _, handle, properties = values
        handle_op, args = defs.get(handle, (None, []))
        if handle_op != "call" or args[0] != "dx.op.createHandleFromBinding":
            continue
        _, bind = defs[args[2]]
        _, props = defs[properties]
        kind = int(defs[props[0]][1][0])
        register, _, space, resource_class = (int(defs[field][1][0]) for field in bind)
        if kind in (14, 32782):
            checked.add(f"static sampler table at byte {air_sampler_offset}")
            if sampler_offset != air_sampler_offset or register >= int(sampler_count):
                failures.add(f"static sampler {register} needs its table at byte {air_sampler_offset}; layout puts it at byte {sampler_offset} with {sampler_count} entries")
        elif kind == 13:
            checked.add("inline constants at byte 0")
            if offsets.get(("constants", register, space)) != 0:
                failures.add(f"inline constants b{register}, space {space} are absent or not at byte 0")
        elif kind == 11 and resource_class == 0:
            checked.add("root SRV at byte 32")
            if offsets.get(("Srv", register, space)) != 32:
                failures.add(f"root SRV t{register}, space {space} is absent or not at byte 32")
    return dict(status="failed" if failures else "passed", reason="; ".join(sorted(failures)), checked=sorted(checked))


def group(capability):
    if capability.startswith("DXIL "):
        name = capability.split()[1]
        if name.startswith(("wave", "quad", "barrier")):
            return "wave and barrier intrinsics"
        if name.startswith(("texture", "sample", "buffer", "rawBuffer", "atomicBin", "atomicCompare")):
            return "resource intrinsics"
        return "other DXIL intrinsics"
    if capability.startswith(("raw atomic ", "raw cmpxchg")):
        return "raw memory atomics"
    return capability


def action_sets(row):
    checks = {route: set(values) for route, values in row["selector_blockers"].items()}
    for attempt in row["attempts"]:
        route = attempt["selector"]
        air = attempt["air"]
        if air["status"] == "failed" and (air["category"] != "unsupported operation" or not checks[route]):
            checks[route].add(air["category"])
        for phase in PHASES[2:]:
            if attempt.get(phase, {}).get("status") in ("failed", "unverified"):
                key = attempt[phase].get("category", phase)
                reason = attempt[phase]["reason"]
                if key == "LLVM verification" and "undefined value '%lane'" in reason:
                    key = "Lighting local thread ID emission"
                checks[route].add(key)
    if row.get("root_arguments", {}).get("status") == "failed":
        for attempt in row["attempts"]:
            if attempt.get("abi", {}).get("status") == "passed":
                checks[attempt["selector"]].add("root argument offsets")
    return list(checks.values())


def normalize_graph_error(text):
    lines = [line for line in text.splitlines() if line and not line.startswith(("thread ", "note: "))]
    for line in lines:
        if ("Err` value:" in line or "unsupported" in line) and not line.startswith("no symbolic graph"):
            return re.sub(r"offset: \d+, ", "", line.split("Err` value: ")[-1])
    return " | ".join(lines) or text


def summarize(rows, previous, workload, outfile):
    by_id = {row["id"]: row for row in rows}
    by_short = defaultdict(list)
    for row in rows:
        if row["kind"] == "container" and row["shader"]:
            by_short[row["shader"]].append(row)
    kinds, families, groups, stage_associations = (defaultdict(Counter) for _ in range(4))
    failures = defaultdict(Counter)
    observed, marginal, combinations, detailed, single_capability, phase_summary, geometry = (
        defaultdict(Counter) for _ in range(7))
    workload_by_source = defaultdict(Counter)
    prior = {}
    for entry in previous:
        identity = entry.get("original_blake3")
        key = (identity, entry.get("rooted_dxil"))
        if identity and key in prior:
            for field in ("dispatch", "indirect_slots", "gpu_ms"):
                prior[key][field] += entry[field]
        else:
            # Keep independent unresolved rows even when all identity fields are absent.
            prior[key if identity else (entry["shader"], entry.get("rooted_dxil"))] = dict(entry)
    for entry in prior.values():
        row = by_id.get(entry.get("original_blake3"))
        if row and row.get("rooted_dxil") == entry.get("rooted_dxil"):
            workload_by_source[row["id"]].update(gpu_ms=entry["gpu_ms"], dispatch=entry["dispatch"],
                                                  indirect_slots=entry["indirect_slots"])
    for row in rows:
        kind = row["kind"]
        family = row["family"]
        stage_associations[kind].update(row["stages"])
        for tally in (kinds[kind], families[f"{kind}/{row['stage']}/{family}"], groups[f"{kind}/{row['stage']}"]):
            tally["rows"] += 1
            tally.update(phase for phase in PHASES if row[phase]["status"] == "passed")
            tally["already_admitted"] += row["runtime_admission"]["status"] == "already_admitted"
            tally["graph_reused"] += bool(row["graph"].get("reused"))
            tally["library_reused"] += bool(row["metallib"].get("reused"))
        for phase in PHASES:
            phase_summary[f"{kind}/{phase}"][row[phase]["status"]] += 1
        if row["stage"] not in COMPUTE:
            continue
        if row["graph"]["status"] != "passed":
            failures[f"{kind}/graph"][normalize_graph_error(row["graph"]["reason"])] += 1
            continue
        if row["abi"]["status"] == "passed":
            continue
        exact = action_sets(row)
        blocks = [frozenset(group(x) for x in route) for route in exact]
        for action in set().union(*blocks):
            observed[action][kind] += 1
            observed[action]["exact_profile_gpu_ms"] += workload_by_source[row["id"]]["gpu_ms"]
        for name in {next(iter(route)) for route in blocks if len(route) == 1}:
            marginal[name][kind] += 1
            marginal[name]["exact_profile_gpu_ms"] += workload_by_source[row["id"]]["gpu_ms"]
        minimum = {route for route in blocks if route and not any(other < route for other in blocks)}
        for option in minimum:
            label = " + ".join(sorted(option))
            combinations[label][kind] += 1
            combinations[label]["exact_profile_gpu_ms"] += workload_by_source[row["id"]]["gpu_ms"]
        for action in set().union(*exact):
            detailed[action][kind] += 1
        for name in {next(iter(route)) for route in exact if len(route) == 1}:
            single_capability[name][kind] += 1
            single_capability[name]["exact_profile_gpu_ms"] += workload_by_source[row["id"]]["gpu_ms"]
            if name == "workgroup geometry":
                shape = "x".join(map(str, row["threads"]))
                geometry[shape][kind] += 1
                geometry[shape]["exact_profile_gpu_ms"] += workload_by_source[row["id"]]["gpu_ms"]
        for attempt in row["attempts"]:
            for phase in PHASES[1:]:
                result = attempt.get(phase, {})
                if result.get("status") in ("failed", "refused", "unverified"):
                    label = result.get("category", phase)
                    failures[f"{kind}/{attempt['selector']}/{phase}"][label] += 1

    active = []
    for entry in prior.values():
        source = by_id.get(entry.get("original_blake3"))
        if source is None and len(by_short[entry["shader"]]) == 1:
            source = by_short[entry["shader"]][0]
        match = ("exact" if source and source.get("rooted_dxil") and
                 source.get("rooted_dxil") == entry.get("rooted_dxil") else "source_only" if source else "absent")
        row = {key: entry.get(key) for key in ("shader", "name", "rooted_dxil", "status", "detail",
                                                "dispatch", "indirect_slots", "gpu_ms", "pipeline_created")}
        row.update(family=source["family"] if source else display_family(entry["name"].split(":")[-1]),
                   pack_join=match, pack_id=source["id"] if source else None,
                   pack_abi=source["abi"]["status"] if source else None,
                   pack_blockers=source.get("selector_blockers") if source else None)
        active.append(row)
    active.sort(key=lambda entry: entry["gpu_ms"], reverse=True)

    # Count each render pipeline once. A pipeline with two unsupported stages is
    # one draw source; GPU samples are intentionally not attributed to its shaders.
    graphics = Counter()
    stage_ids = defaultdict(set)
    joined_graphics = defaultdict(set)
    for pipeline in workload["pipelines"]:
        stages = [x for x in pipeline["stages"] if x["stage"] != "compute"]
        if not stages:
            continue
        for stage in stages:
            stage_ids[stage["stage"]].add(stage["shader"])
            if len(by_short[stage["shader"]]) == 1:
                joined_graphics[stage["stage"]].add(stage["shader"])
        graphics.update(pipeline["operations"])
        graphics["pipelines"] += 1

    summary = dict(kinds=kinds, by_stage=groups, by_family=families, stage_associations=stage_associations, failures=failures,
                   phase_status=phase_summary, capability_present=observed, optimistic_single_category=marginal,
                   minimal_observed_category_sets=combinations, detailed_blocker_incidence=detailed,
                   optimistic_single_capability=single_capability,
                   geometry_only_by_threadgroup=geometry,
                   workload_graphics=dict(operations=graphics, unique_shaders={k: len(v) for k,v in stage_ids.items()},
                                          unique_pack_joins={k: len(v) for k,v in joined_graphics.items()}),
                   workload_compute=active)
    outfile.write_text(json.dumps(summary, indent=2) + "\n")
    with outfile.with_name("flat.csv").open("w") as stream:
        fields = ["id", "shader", "stage", "kind", "family", "names", *PHASES, "runtime_admission", "rooted_dxil"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(dict(id=row["id"], shader=row["shader"], stage=row["stage"], kind=row["kind"],
                                 family=row["family"], names="|".join(row["names"]),
                                 rooted_dxil=row.get("rooted_dxil", ""), **{
                                     p: row[p]["status"] for p in (*PHASES, "runtime_admission")}))
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("census", "inventory", "previous", "workload", "summary"):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    with args.census.open() as stream:
        rows = [json.loads(line) for line in stream]
    refine_inventory(rows, args.inventory)
    for row in rows:
        admission = row["runtime_admission"]
        if admission["status"] != "already_admitted":
            if not row.get("rooted_dxil"):
                reason = "no exact rooted compute identity for manifest lookup"
            elif row["kind"] == "packed_variant":
                reason = "packed native variant identity is absent from the 471-entry gameplay manifest"
            else:
                reason = "exact source and rooted DXIL identity is absent from the 471-entry gameplay manifest"
            row["runtime_admission"] = dict(status="not_listed", reason=reason)
        evidence = admission.get("execution_evidence", {})
        row["execution_validation"] = dict(
            prior_in_game_completion=bool(evidence.get("prior_in_game_completion")),
            synthetic_differential=bool(evidence.get("synthetic_differential")),
            tested_in_census=False,
        )
        if row["abi"]["status"] == "passed":
            selected = next((attempt for attempt in row["attempts"]
                             if attempt.get("abi", {}).get("status") == "passed"), {})
            row["root_arguments"] = root_argument_check(row, selected.get("sampler_offset", 40))
            if row["root_arguments"]["status"] == "failed":
                row["bridge_abi"] = row["abi"]
                row["abi"] = row["root_arguments"]
    result = summarize(rows, json.loads(args.previous.read_text())["results"],
                       json.loads(args.workload.read_text()), args.summary)
    with args.summary.with_name("coverage.jsonl").open("w") as stream:
        for row in rows:
            stream.write(json.dumps(row, separators=(",", ":")) + "\n")
    print(json.dumps(result["kinds"], indent=2))


if __name__ == "__main__":
    main()

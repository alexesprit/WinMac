//! Offline inventory of shader containers and the roles referenced by the pipeline pack.
use std::{
    collections::HashSet,
    env, fs,
    io::{self, BufWriter, Write},
    path::Path,
};
use winmac_game::{sgd5, shaderpack};
use winmac_shader::{Container, FourCC, HwStage, native_programs};

fn clean(text: &str) -> String {
    text.replace(['\t', '\r', '\n'], " ")
}

fn program_key(code: &[u8]) -> String {
    if let Some(id) = shaderpack::program_id(code) {
        return id.iter().map(|byte| format!("{byte:02x}")).collect();
    }
    blake3::hash(code).to_string()
}

fn main() -> io::Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    assert!(args.len() >= 2, "usage: pack_inventory out RPF [EXE ...]");
    let out = Path::new(&args[0]);
    fs::create_dir(out)?;
    fs::create_dir(out.join("containers"))?;
    let mut inventory = BufWriter::new(fs::File::create(out.join("sources.tsv"))?);
    let mut refs = BufWriter::new(fs::File::create(out.join("pack.tsv"))?);
    writeln!(
        inventory,
        "blake3\tfile\toffset\tname\tengine\tstage\tprograms\treason"
    )?;
    writeln!(refs, "file\trole\tengine\tprogram\tfspx_blake3\treason")?;
    let mut written = HashSet::new();
    let mut cs_programs = HashSet::new();
    for file in &args[1..] {
        let data = fs::read(file)?;
        let databases = sgd5::databases(&data);
        let mut record = |offset: usize,
                          name: &str,
                          engine: String,
                          slot: &str,
                          bytes: Option<&[u8]>|
         -> io::Result<()> {
            let file = clean(file);
            let name = clean(name);
            let Some(bytes) = bytes else {
                return writeln!(
                    inventory,
                    "\t{file}\t{offset:x}\t{name}\t{engine}\t{slot}\t\tcorrupt deflate record"
                );
            };
            let Ok(c) = Container::parse(bytes) else {
                return writeln!(
                    inventory,
                    "\t{file}\t{offset:x}\t{name}\t{engine}\t{slot}\t\tinvalid DXBC container"
                );
            };
            let size = u32::from_le_bytes(bytes[24..28].try_into().unwrap()) as usize;
            let bytes = &bytes[..size];
            let hash = blake3::hash(bytes).to_string();
            let mut problems = String::new();
            let mut stage = slot.to_owned();
            let mut keys = Vec::new();
            match c
                .part(FourCC::DXIL)
                .or(c.part(FourCC::ACCC))
                .map(|part| native_programs(part.data))
            {
                Some(Ok(native)) if !native.is_empty() => {
                    stage = format!("{:?}", native[0].stage);
                    for p in native {
                        let key = program_key(&p.code);
                        if p.stage == HwStage::Cs {
                            cs_programs.insert(key.clone());
                            stage = "Cs".to_owned();
                        }
                        keys.push(format!("{:?}:{key}", p.stage));
                    }
                }
                Some(Err(e)) => problems = e.to_string(),
                _ => problems = "no native program".to_owned(),
            };
            if matches!(stage.as_str(), "Cs" | "compute" | "unknown")
                && written.insert(hash.clone())
            {
                fs::write(out.join("containers").join(format!("{hash}.cdxil")), bytes)?;
            }
            writeln!(
                inventory,
                "{hash}\t{file}\t{offset:x}\t{name}\t{engine}\t{stage}\t{}\t{}",
                keys.join(","),
                clean(&problems)
            )
        };
        if databases.is_empty() {
            for r in sgd5::records(&data) {
                record(
                    r.offset,
                    r.name.unwrap_or(""),
                    String::new(),
                    "unknown",
                    r.unpack().as_deref(),
                )?;
            }
        } else {
            for db in &databases {
                for (slot, shaders) in sgd5::STAGES.iter().zip(&db.shaders) {
                    for shader in shaders {
                        let r = shader.record;
                        record(
                            r.offset,
                            r.name.unwrap_or(""),
                            format!("{:016x}", shader.hash),
                            *slot,
                            r.unpack().as_deref(),
                        )?;
                    }
                }
            }
        }
        for offset in memchr::memmem::find_iter(&data, b"DXBC") {
            if Container::parse(&data[offset..]).is_ok() {
                record(offset, "", String::new(), "unknown", Some(&data[offset..]))?;
            }
        }
    }
    for file in &args[1..] {
        let data = fs::read(file)?;
        if !data.starts_with(shaderpack::MAGIC) && !sgd5::is_sgd5(&data) {
            continue;
        }
        let Some(bytes) = shaderpack::find(&data) else {
            continue;
        };
        let pack = shaderpack::Pack::parse(&bytes).map_err(io::Error::other)?;
        let file = clean(file);
        for g in pack.graphics() {
            for (role, stage) in shaderpack::STAGES.iter().zip(g.stages) {
                if let Some(shader) = stage {
                    let key = program_key(shader.program);
                    writeln!(refs, "{file}\t{role}\t{:016x}\t{key}\t\t", g.shader_hash)?;
                }
            }
        }
        for c in pack.compute() {
            let key = program_key(c.stage.program);
            let mut digest = String::new();
            let mut reason = "";
            if let Some(bytes) = c.fspx_container() {
                digest = blake3::hash(&bytes).to_string();
                // Preserve packed variants independently of the original source.
                if written.insert(digest.clone()) {
                    fs::write(
                        out.join("containers").join(format!("{digest}.cdxil")),
                        bytes,
                    )?;
                }
            } else if !cs_programs.contains(&key) {
                reason = "pack compute metadata cannot reconstruct an FSPX container";
            }
            writeln!(
                refs,
                "{file}\tCS\t{:016x}\t{key}\t{digest}\t{reason}",
                c.shader_hash
            )?;
        }
    }
    inventory.flush()?;
    refs.flush()
}

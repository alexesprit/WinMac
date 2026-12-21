//! Series S output and render sizes for temporal MetalFX and FSR 4 on macOS.
//! Measured on M5 Pro only (Apple family 10). Other families are untested.

use winmac_loader::{resolution, upscaler, virtual_ui};

type Size = (u32, u32);
const FHD: Size = (1920, 1080);
const QHD: Size = (2560, 1440);
const UHD: Size = (3840, 2160);

// Reserve for both the scene and a separate 4K UI even if the title
// combines them at 4K. Use the custom path's conservative allowance.
fn budget((w, h): Size) -> u32 {
    ((w * h + UHD.0 * UHD.1) * 12 + (2 << 20)).next_multiple_of(1 << 16)
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Plan {
    pub output: Size,
    pub input: Size,
    scale: f32,
    virtual_ui: bool,
}

const HEAP: u64 = 2199 << 20;
const PAGES: u32 = 0x2c60;
// Match the limit already used with these guest pool sizes on Series X.
const MAX_INPUT: Size = upscaler::MAX_SERIES_X_FFX_RENDER;

fn dimensions(spec: &str) -> Option<Size> {
    let (w, h) = spec.trim().split_once(['x', 'X'])?;
    Some((w.trim().parse().ok()?, h.trim().parse().ok()?))
}

fn preset(mode: &str) -> Result<f32, String> {
    match mode {
        "native" => Ok(1.0),
        "ultra-quality" | "ultra_quality" | "ultra quality" => Ok(0.77),
        "quality" => Ok(2.0 / 3.0),
        "balanced" => Ok(0.58),
        "performance" => Ok(0.5),
        "ultra-performance" | "ultra_performance" | "ultra performance" => Ok(1.0 / 3.0),
        _ => mode.strip_suffix('%').and_then(|n| n.parse::<u32>().ok())
            .filter(|p| (50..=66).contains(p)).map(|p| p as f32 / 100.0)
            .ok_or_else(|| format!("WINMAC_UPSCALER_MODE={mode}: expected native, ultra-quality, quality, balanced, performance, ultra-performance or 50% through 66%")),
    }
}

fn minimum_side(output: u32, alignment: u32) -> u32 {
    output.div_ceil(3).next_multiple_of(alignment)
}

fn grid(output: Size, scale: f32) -> Size {
    if scale == 1.0 {
        return output;
    }
    // MetalFX rejects more than 3x on either axis, even when used as
    // fallback for FSR 4. Nearest-tile rounding alone gives 848 for 2560.
    let side = |n: u32| {
        let tiles = (n as f32 * scale / 16.0).round() as u32;
        (tiles * 16).clamp(minimum_side(n, 16), n)
    };
    (side(output.0), side(output.1))
}

// The title truncates both dimensions. Round the multiplier up by one
// float step if either product falls just short of the requested size.
fn cover_scale(output: Size, input: Size) -> f32 {
    let scale = (input.0 as f32 / output.0 as f32).max(input.1 as f32 / output.1 as f32);
    let (w, h) = upscaler::render_size(output, scale);
    if w < input.0 || h < input.1 {
        scale.next_up()
    } else {
        scale
    }
}

impl Plan {
    // The two axes of a preset are rounded separately. Ask the title for
    // enough space on both axes, then trim to the grid in its size hook.
    fn new(output: Size, input: Size, scale: f32) -> Result<Self, String> {
        if input.0 < minimum_side(output.0, 2) || input.1 < minimum_side(output.1, 2) {
            return Err(
                "Series S temporal upscaling requires at least one third of each output dimension"
                    .into(),
            );
        }
        if input.0 > MAX_INPUT.0 || input.1 > MAX_INPUT.1 {
            return Err(format!(
                "{}x{} exceeds the Series S render pool limit of 2560x1440. Choose quality or lower at 4K",
                input.0, input.1
            ));
        }
        if input.0 > output.0
            || input.1 > output.1
            || !input.0.is_multiple_of(2)
            || !input.1.is_multiple_of(2)
        {
            return Err(
                "Series S requires even render dimensions no larger than the output".into(),
            );
        }
        let scale = if upscaler::render_size(output, scale) == input {
            scale
        } else {
            cover_scale(output, input)
        };
        Ok(Self {
            output,
            input,
            scale,
            virtual_ui: false,
        })
    }

    fn needs_size_hook(self) -> bool {
        upscaler::render_size(self.output, self.scale) != self.input
    }

    // Only shrink the title's result for this plan's output. The original
    // function returns the same height it stores in the output arguments.
    pub(crate) fn hook_size(
        self,
        output: (i32, i32),
        allocated: (i32, i32),
        result: i32,
    ) -> Option<(i32, i32)> {
        let size = (self.input.0 as i32, self.input.1 as i32);
        (output == (self.output.0 as i32, self.output.1 as i32)
            && result == allocated.1
            && size.0 <= allocated.0
            && size.1 <= allocated.1)
            .then_some(size)
    }

    fn explicit(output: Size, spec: &str) -> Result<Self, String> {
        let invalid = || {
            format!(
                "WINMAC_RENDER_SIZE={spec}: expected an even 16:9 size between one third and all of the output, or a matching 16-pixel grid"
            )
        };
        let input = dimensions(spec).ok_or_else(invalid)?;
        let scale = cover_scale(output, input);
        if !(1.0 / 3.0..=1.0).contains(&scale) {
            return Err(invalid());
        }
        if upscaler::render_size(output, scale) != input {
            // The rounding intervals for both tiles must share a ratio.
            let lower = |n: u32, out| (n as f32 - 8.0) / out as f32;
            let first = lower(input.0, output.0)
                .max(lower(input.1, output.1))
                .max(1.0 / 3.0);
            if grid(output, first) != input {
                return Err(invalid());
            }
        }
        Self::new(output, input, scale)
    }
}

pub fn requested(
    series_s: bool,
    darwin: bool,
    env: impl Fn(&str) -> Option<String>,
) -> Result<Option<Plan>, String> {
    let value = |key: &str| env(key).filter(|s| !s.trim().is_empty());
    let on = |key| {
        value(key).is_some_and(|s| {
            !matches!(
                s.trim().to_ascii_lowercase().as_str(),
                "0" | "off" | "false" | "no"
            )
        })
    };
    if !series_s
        || !darwin
        || value("WINMAC_GPU").as_deref() != Some("metal")
        || on("WINMAC_ULTRAWIDE")
        || !matches!(
            value("WINMAC_FIDELITYFX_METALFX").as_deref().map(str::trim),
            Some("temporal" | "1")
        )
    {
        return Ok(None);
    }
    let output_spec = value(resolution::SWITCH);
    let output = match &output_spec {
        None => FHD,
        Some(spec) => match dimensions(spec) {
            Some(size @ (FHD | QHD | UHD)) => size,
            _ => return Ok(None),
        },
    };
    let size = value(upscaler::RENDER_SIZE_SWITCH);
    let scale = value(upscaler::RENDER_SCALE_SWITCH);
    let mode = value("WINMAC_UPSCALER_MODE").unwrap_or_else(|| "balanced".into());
    let mode = mode.trim().to_ascii_lowercase();
    // Leave existing 1080p settings with the stock picker and scale patches
    // when the loader can already express them within the original pools.
    if output == FHD {
        let original = upscaler::wanted_render_scale(
            size.as_deref(),
            scale.as_deref(),
            output_spec.as_ref().map(|_| FHD),
            true,
        );
        match original {
            Some(Ok((_, input))) if !large_pools(output, input) => return Ok(None),
            None if matches!(mode.as_str(), "balanced" | "quality") || mode.ends_with('%') => {
                return Ok(None);
            }
            _ => {}
        }
    }
    if let Some(kind) = value(upscaler::UPSCALER_SWITCH)
        && upscaler::wanted_upscaler(&kind)? == 6
    {
        return Ok(None);
    }
    let mut plan = if let Some(spec) = size {
        Plan::explicit(output, &spec)?
    } else if let Some(spec) = scale {
        let ratio = upscaler::parse_render_scale(&spec)
            .filter(|s| (1.0 / 3.0..=1.0).contains(s))
            .ok_or_else(|| {
                format!("WINMAC_RENDER_SCALE={spec}: expected a multiplier between 1/3 and 1")
            })?;
        // The loader rounds down. At the 3x boundary that can undershoot
        // the minimum (2560 / 3 needs at least 854 even pixels).
        let floor = cover_scale(
            output,
            (minimum_side(output.0, 2), minimum_side(output.1, 2)),
        );
        let ratio = upscaler::align_even_scale(output, ratio).max(floor);
        Plan::new(output, upscaler::render_size(output, ratio), ratio)?
    } else {
        let ratio = preset(&mode)?;
        Plan::new(output, grid(output, ratio), ratio)?
    };
    if output != FHD
        && matches!(value("WINMAC_FSR4").as_deref(), Some("1" | "412"))
        && !matches!(
            value("WINMAC_FSR4_MODE").as_deref(),
            None | Some("lite" | "lite-pixfix" | "lite-rg")
        )
    {
        return Err(
            "For Series S output above 1080p, use WINMAC_FSR4_MODE=lite or WINMAC_FSR4=0".into(),
        );
    }
    plan.virtual_ui = virtual_ui::wanted(value(virtual_ui::SWITCH).as_deref(), output, false);
    Ok(Some(plan))
}

fn large_pools(output: Size, input: Size) -> bool {
    output != FHD || input.0 > 1280 || input.1 > 720
}

fn mov_eax(value: u32) -> Vec<u8> {
    [&[0xb8], &value.to_le_bytes()[..]].concat()
}

fn check_map_target(
    ui: &virtual_ui::Table,
    image_size: u32,
    sections: &[winmac_pe::SectionInfo],
) -> Result<(), &'static str> {
    // The map cursor call ends 32 bytes into its patch. Its destination
    // comes from the profile and is not itself a patch site.
    let target = ui.map_norm_to_world;
    let next = ui
        .map_cursor_world
        .0
        .checked_add(32)
        .ok_or("invalid map cursor call")?;
    if target == 0
        || target >= image_size
        || i32::try_from(i64::from(target) - i64::from(next)).is_err()
        || !sections.iter().any(|section| {
            section.characteristics & 0x2000_0000 != 0
                && target
                    .checked_sub(section.rva)
                    .is_some_and(|offset| offset < section.virtual_size.min(section.file_size))
        })
    {
        return Err("invalid virtual UI map_norm_to_world call target");
    }
    Ok(())
}

fn sites(
    plan: Plan,
    res: &resolution::Table,
    table: &upscaler::Table,
    ui: Option<&virtual_ui::Table>,
) -> Result<Vec<resolution::Site>, &'static str> {
    let Plan {
        output,
        input,
        scale,
        ..
    } = plan;
    // Use the standard setter and guard to avoid the custom picker edit
    // and its use of the same padding as the guard.
    if !res.modes.contains(&output) {
        return Err("output missing from the resolution table");
    }
    let mut sites = resolution::sites(res, output.0, output.1)?;
    sites.extend(upscaler::upscaler_sites(table, 7)?);
    sites.extend(upscaler::render_scale_sites(table, scale)?);
    if let Some(ui) = ui {
        sites.extend(virtual_ui::sites(ui, output.0, output.1)?);
    }
    if !large_pools(output, input) {
        return Ok(sites);
    }
    // The profile has no fields for the back buffers, heap or alias pages.
    // Check both mov eax instructions in full. The heap size is data.
    sites.extend([
        (0x0247_ad45, mov_eax(0x0520_0000), mov_eax(budget(output))),
        (
            0x0618_6268,
            (1277u64 << 20).to_le_bytes().to_vec(),
            HEAP.to_le_bytes().to_vec(),
        ),
        (0x01d4_88ac, mov_eax(0x1290), mov_eax(PAGES)),
    ]);
    Ok(sites)
}

fn verify_sites(
    sites: &[resolution::Site],
    hook: Option<(u32, &[u8])>,
    matches: impl Fn(u32, &[u8]) -> bool,
) -> Result<(), String> {
    let mut ranges = Vec::new();
    let patches = sites
        .iter()
        .map(|(rva, expected, replacement)| (*rva, expected.as_slice(), replacement.len()));
    let detour = hook.map(|(rva, entry)| (rva, entry, entry.len()));
    for (rva, expected, len) in patches.chain(detour) {
        let end = u64::from(rva) + expected.len() as u64;
        if len == 0
            || len > expected.len()
            || ranges
                .iter()
                .any(|&(start, stop)| u64::from(rva) < stop && start < end)
        {
            return Err(format!(
                "Series S output: invalid or overlapping patch at {rva:#x}"
            ));
        }
        ranges.push((u64::from(rva), end));
        if !matches(rva, expected) {
            return Err(format!(
                "Series S output: title bytes differ or are unavailable at {rva:#x}"
            ));
        }
    }
    Ok(())
}

#[cfg(windows)]
pub fn apply(image: &winmac_loader::LoadedImage, plan: Plan) -> Result<(), String> {
    let Plan { output, input, .. } = plan;
    let (res, res_origin) = crate::tables::resolution(None)?;
    let (up, up_origin) = crate::tables::upscaler(None)?;
    let ui = plan
        .virtual_ui
        .then(|| crate::tables::virtual_ui(None))
        .transpose()?;
    let info = image.info();
    if let Some((table, _)) = &ui {
        check_map_target(table, info.size_of_image, &info.sections)?;
    }
    let sites = sites(plan, &res, &up, ui.as_ref().map(|(table, _)| table))
        .map_err(|reason| format!("Series S output: {reason}"))?;
    let base = image.base() as u64;
    let hook = plan.needs_size_hook().then(|| {
        let entry = &crate::hooks::SIZE_ENTRY;
        (entry.rva as u32, entry.entry)
    });
    verify_sites(&sites, hook, |rva, expected| {
        let Some(last) = rva.checked_add(expected.len() as u32 - 1) else {
            return false;
        };
        if last >= info.size_of_image
            || !info.sections.iter().any(|section| {
                rva >= section.rva
                    && last - section.rva < section.file_size
                    // The guard occupies file-backed padding on the final mapped code page.
                    && (last - section.rva) / 4096 <= section.virtual_size.saturating_sub(1) / 4096
                    && section.characteristics & 0x4000_0000 != 0
            })
        {
            return false;
        }
        // SAFETY: the full range is in a readable, file-backed mapped section.
        unsafe {
            std::slice::from_raw_parts((base + u64::from(rva)) as *const u8, expected.len())
                == expected
        }
    })?;
    // No title thread has run. Verify the complete plan first, and abort
    // startup if any write fails. Writes are private to this mapped image.
    if hook.is_some() {
        crate::hooks::series_s_render_size(image.base(), plan)?;
    }
    for (rva, expected, replacement) in sites {
        if !winmac_loader::patch_code(base, rva, &expected[..replacement.len()], &replacement) {
            return Err(format!(
                "Series S output: could not write title patch at {rva:#x}"
            ));
        }
    }
    if let Some((_, origin)) = ui {
        println!(
            "virtual ui     on: virtual 3840x2160 UI scaled to {}x{} ({origin})",
            output.0, output.1
        );
    }
    println!(
        "Series S MetalFX: requested {}x{} -> {}x{}, guest back buffers {} bytes (resolution {res_origin}, upscaler {up_origin})",
        input.0,
        input.1,
        output.0,
        output.1,
        if large_pools(output, input) {
            budget(output)
        } else {
            82 << 20
        }
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn built_in_sites(plan: Plan) -> Result<Vec<resolution::Site>, &'static str> {
        let ui = plan.virtual_ui.then(virtual_ui::built_in);
        sites(
            plan,
            &resolution::built_in(),
            &upscaler::built_in(),
            ui.as_ref(),
        )
    }

    fn request(output: &str, options: &[(&str, &str)]) -> Result<Option<Plan>, String> {
        requested(true, true, |name| {
            options
                .iter()
                .find(|(key, _)| *key == name)
                .map(|&(_, value)| value.to_owned())
                .or_else(|| match name {
                    "WINMAC_GPU" => Some("metal".into()),
                    "WINMAC_FIDELITYFX_METALFX" => Some("temporal".into()),
                    "WINMAC_OUTPUT" => Some(output.into()),
                    _ => None,
                })
        })
    }

    const MODE: &str = "WINMAC_UPSCALER_MODE";
    const SIZE: &str = "WINMAC_RENDER_SIZE";
    const SCALE: &str = "WINMAC_RENDER_SCALE";

    #[test]
    fn fixed_hook_only_trims_matching_allocations() {
        let plan = request("2560x1440", &[(MODE, "balanced")])
            .unwrap()
            .unwrap();
        assert!(plan.needs_size_hook());
        let output = (2560, 1440);
        assert_eq!(plan.hook_size(output, (1488, 837), 837), Some((1488, 832)));
        assert_eq!(plan.hook_size((1920, 1080), (1488, 837), 837), None);
        assert_eq!(plan.hook_size(output, (1487, 837), 837), None);
        assert_eq!(plan.hook_size(output, (1488, 831), 831), None);
        assert_eq!(plan.hook_size(output, (1488, 837), 836), None);
    }

    #[test]
    fn virtual_ui_call_requires_reachable_file_backed_code() {
        let mut ui = virtual_ui::built_in();
        let code = ui.map_norm_to_world;
        let mut sections = [winmac_pe::SectionInfo {
            name: ".text".into(),
            rva: code,
            virtual_size: 128,
            file_offset: 0,
            file_size: 64,
            characteristics: 0x6000_0020,
        }];
        assert!(check_map_target(&ui, code + 128, &sections).is_ok());
        assert!(check_map_target(&ui, code, &sections).is_err());
        for address in [0, code - 1, code + 64, code + 128] {
            ui.map_norm_to_world = address;
            assert!(check_map_target(&ui, u32::MAX, &sections).is_err());
        }
        ui.map_norm_to_world = code;
        sections[0].characteristics = 0x4000_0040;
        assert!(check_map_target(&ui, u32::MAX, &sections).is_err());
        sections[0].characteristics = 0x6000_0020;
        for caller in [0xf000_0000, u32::MAX] {
            ui.map_cursor_world.0 = caller;
            assert!(check_map_target(&ui, u32::MAX, &sections).is_err());
        }
    }

    #[test]
    fn temporal_mode_accepts_the_same_whitespace_as_fidelityfx() {
        let normal = request("2560x1440", &[]).unwrap().unwrap();
        for mode in [" temporal ", " 1 "] {
            assert_eq!(
                request("2560x1440", &[("WINMAC_FIDELITYFX_METALFX", mode)]),
                Ok(Some(normal))
            );
        }
    }

    #[test]
    fn pool_changes_require_the_original_mov_eax_opcode() {
        let plan = request("2560x1440", &[]).unwrap().unwrap();
        let patches = built_in_sites(plan).unwrap();
        for opcode in [0x0247_ad45, 0x01d4_88ac] {
            assert!(
                verify_sites(&patches, None, |rva, expected| {
                    rva != opcode || expected.first() == Some(&0xb9)
                })
                .is_err()
            );
        }
    }

    #[test]
    fn unchanged_routes_do_not_get_a_second_picker_or_scale_patch() {
        for output in ["", "1920x1080", "1280x720", "3440x1440"] {
            for mode in ["", "balanced", "quality", "58%"] {
                assert_eq!(
                    request(output, &[(MODE, mode), ("WINMAC_UPSCALER", "metalfx")]),
                    Ok(None)
                );
            }
        }
        for option in [
            ("WINMAC_GPU", "other"),
            ("WINMAC_ULTRAWIDE", "1"),
            ("WINMAC_UPSCALER", "own"),
            ("WINMAC_FIDELITYFX_METALFX", "spatial"),
        ] {
            assert_eq!(request("2560x1440", &[option]), Ok(None));
        }
        for option in [(SIZE, "1280x720"), (SCALE, "0.2"), (SCALE, "0.5")] {
            assert_eq!(request("1920x1080", &[option]), Ok(None));
        }
        assert_eq!(requested(false, true, |_| panic!()), Ok(None));
        assert_eq!(requested(true, false, |_| panic!()), Ok(None));
    }

    #[test]
    fn presets_round_each_axis_and_explicit_sizes_round_trip() {
        for (output, mode, input) in [
            ("1920x1080", "performance", (960, 544)),
            ("1920x1080", "ultra-performance", (640, 368)),
            ("1920x1080", "ultra-quality", (1472, 832)),
            ("1920x1080", "native", FHD),
            ("2560x1440", "ultra-performance", (864, 480)),
            ("2560x1440", "performance", (1280, 720)),
            ("2560x1440", "balanced", (1488, 832)),
            ("2560x1440", "quality", (1712, 960)),
            ("2560x1440", "ultra-quality", (1968, 1104)),
            ("2560x1440", "native", QHD),
            ("3840x2160", "ultra-performance", (1280, 720)),
            ("3840x2160", "performance", (1920, 1088)),
            ("3840x2160", "balanced", (2224, 1248)),
            ("3840x2160", "quality", QHD),
        ] {
            let plan = request(output, &[(MODE, mode)]).unwrap().unwrap();
            assert_eq!(plan.input, input, "{output} {mode}");
            let (w, h) = upscaler::render_size(plan.output, plan.scale);
            assert!(w >= input.0 && h >= input.1);
            assert_eq!(plan.needs_size_hook(), (w, h) != input);
            let spec = format!("{}x{}", input.0, input.1);
            assert_eq!(
                request(output, &[(SIZE, &spec)]).unwrap().unwrap().input,
                input
            );
        }
    }

    #[test]
    fn size_then_scale_then_preset_with_launcher_defaults() {
        for output in ["1920x1080", "2560x1440", "3840x2160"] {
            let plan = request(
                output,
                &[
                    (SIZE, "1600x900"),
                    (SCALE, "0.5"),
                    (MODE, "balanced"),
                    ("WINMAC_UPSCALER", "metalfx"),
                    ("WINMAC_METALFX_FG", "1"),
                    ("WINMAC_SETTINGS_MENU", "1"),
                ],
            )
            .unwrap()
            .unwrap();
            assert_eq!(plan.input, (1600, 900));
            assert!(!plan.needs_size_hook());
            assert_eq!(built_in_sites(plan).unwrap().len(), 12);
            let p = request(output, &[(SIZE, "1706x960")]).unwrap().unwrap();
            assert_eq!(p.input, (1706, 960));
        }
        let scaled = request("2560x1440", &[(SCALE, "0.625"), (MODE, "quality")])
            .unwrap()
            .unwrap();
        assert_eq!(scaled.input, (1600, 900));
        assert_eq!(
            request("2560x1440", &[]).unwrap().unwrap().input,
            (1488, 832)
        );
        assert_eq!(
            request("3840x2160", &[(SIZE, "1920x1080")])
                .unwrap()
                .unwrap()
                .input,
            FHD
        );
        let small = request("1920x1080", &[(SIZE, "1120x624")])
            .unwrap()
            .unwrap();
        assert_eq!(built_in_sites(small).unwrap().len(), 9);
    }

    #[test]
    fn higher_outputs_accept_lite_and_reject_full_models() {
        for output in ["2560x1440", "3840x2160"] {
            let normal = request(output, &[(SIZE, "1600x900")]).unwrap().unwrap();
            for mode in ["", "lite", "lite-pixfix", "lite-rg"] {
                assert_eq!(
                    request(
                        output,
                        &[
                            (SIZE, "1600x900"),
                            ("WINMAC_FSR4", "1"),
                            ("WINMAC_FSR4_MODE", mode)
                        ]
                    ),
                    Ok(Some(normal))
                );
            }
            for mode in ["full", "full-exact", "full-lossy", "full-rg", "typo"] {
                assert!(
                    request(
                        output,
                        &[("WINMAC_FSR4", "412"), ("WINMAC_FSR4_MODE", mode)]
                    )
                    .is_err()
                );
                assert_eq!(
                    request(output, &[("WINMAC_FSR4_MODE", mode)]),
                    request(output, &[])
                );
            }
        }
        assert_eq!(
            request(
                "1920x1080",
                &[("WINMAC_FSR4", "1"), ("WINMAC_FSR4_MODE", "full")]
            ),
            Ok(None)
        );
    }

    #[test]
    fn enforce_temporal_limit_after_tile_rounding() {
        let boundary = request("2560x1440", &[(SCALE, "0.33333334")])
            .unwrap()
            .unwrap();
        assert_eq!(boundary.input, (854, 480));
        assert!(request("2560x1440", &[(SIZE, "848x480")]).is_err());
        assert!(request("3840x2160", &[(SIZE, "1024x576")]).is_err());
        assert!(request("3840x2160", &[(SIZE, "1280x720")]).is_ok());
    }

    #[test]
    fn virtual_ui_is_optional_below_4k_and_unused_at_4k() {
        let enabled = [("WINMAC_VIRTUAL_4K_UI", "1")];
        assert_eq!(request("3840x2160", &enabled), request("3840x2160", &[]));
        let plan = request("2560x1440", &enabled).unwrap().unwrap();
        let patches = built_in_sites(plan).unwrap();
        assert_eq!(patches.len(), 26);
        verify_sites(&patches, None, |_, _| true).unwrap();
    }

    #[test]
    fn unsupported_requests_fail_before_patching() {
        for option in [
            (SIZE, "1600x800"),
            (SIZE, "0x0"),
            (SIZE, "1281x720"),
            (SIZE, "960x540"),
            (SIZE, "3840x2160"),
            (SCALE, "NaN"),
            (SCALE, "0.2"),
            (MODE, "native"),
            (MODE, "ultra-quality"),
            (MODE, "unknown"),
        ] {
            assert!(request("3840x2160", &[option]).is_err(), "{option:?}");
        }
    }

    #[test]
    fn respects_profile_sites_and_modes() {
        let plan = request("2560x1440", &[(SIZE, "1600x900")])
            .unwrap()
            .unwrap();
        let mut res = resolution::built_in();
        let mut up = upscaler::built_in();
        res.pool_check.0 += 128;
        up.picker_copy.0 += 128;
        let patches = sites(plan, &res, &up, None).unwrap();
        for rva in [res.pool_check.0, up.picker_copy.0] {
            assert!(patches.iter().any(|site| site.0 == rva));
        }
        verify_sites(&patches, None, |_, _| true).unwrap();
        assert!(
            verify_sites(&patches, Some((res.pool_check.0 + 1, &[0; 5])), |_, _| true).is_err()
        );
        up.picker_copy.1.clear();
        assert!(sites(plan, &res, &up, None).is_err());
        res.modes.retain(|&mode| mode != QHD);
        assert!(sites(plan, &res, &upscaler::built_in(), None).is_err());
    }

    #[test]
    fn plans_cover_both_planes() {
        let tiled_pair = |(w, h): (u32, u32)| w.div_ceil(128) * h.div_ceil(128) * (2 << 16);
        assert_eq!(
            (tiled_pair(QHD) + tiled_pair(UHD)).next_multiple_of(2 << 20),
            94 << 20
        );
        assert_eq!(budget(UHD), 201_195_520);
        assert!(budget(UHD) >= 2 * tiled_pair(UHD));
        assert_eq!(budget(QHD), 139 * (1 << 20) + (2 << 16));
        assert_eq!(PAGES * (1 << 16), 710 << 20);
        for (output, scale, input) in [
            (UHD, 5.0 / 12.0, (1600, 900)),
            (QHD, 0.5, (1280, 720)),
            (QHD, 0.625, (1600, 900)),
            (QHD, 2.0 / 3.0, (1706, 960)),
        ] {
            assert_eq!(upscaler::render_size(output, scale), input);
            let mut plan = built_in_sites(Plan {
                output,
                input,
                scale,
                virtual_ui: false,
            })
            .unwrap();
            let setter = plan
                .iter()
                .find(|s| s.0 == resolution::built_in().output.0)
                .unwrap();
            assert_eq!(setter.2[1..5], output.0.to_le_bytes());
            assert_eq!(setter.2[12..16], output.1.to_le_bytes());
            assert_eq!(plan.len(), 12);
            verify_sites(&plan, None, |_, _| true).unwrap();
            plan.sort_by_key(|site| site.0);
            assert!(
                plan.windows(2)
                    .all(|pair| pair[0].0 + pair[0].1.len() as u32 <= pair[1].0)
            );
            let table = upscaler::built_in();
            let ffx = plan
                .iter()
                .find(|site| site.0 == table.ffx_scale.0)
                .unwrap();
            assert_eq!(ffx.2[1..5], scale.to_le_bytes());
            for (rva, bytes) in [
                (0x0247_ad45, mov_eax(budget(output))),
                (0x0618_6268, HEAP.to_le_bytes().to_vec()),
                (0x01d4_88ac, vec![0xb8, 0x60, 0x2c, 0, 0]),
            ] {
                assert_eq!(plan.iter().find(|site| site.0 == rva).unwrap().2, bytes);
            }
            for picker in [table.picker.0, table.picker_copy.0] {
                let site = plan.iter().find(|site| site.0 == picker).unwrap();
                assert_eq!(site.2, [0xb8, 7, 0, 0, 0, 0xc3]);
            }
            assert!(
                plan.iter()
                    .any(|site| site.0 == resolution::built_in().divide.0)
            );
            assert!(verify_sites(&plan, None, |rva, _| rva != table.picker.0).is_err());
            plan.push(plan[0].clone());
            assert!(verify_sites(&plan, None, |_, _| true).is_err());
        }
    }
}

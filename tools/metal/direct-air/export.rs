use std::{env,fs,path::PathBuf};
use winmac_shader::emit::{Options, root::{Visibility, with_root_signature}, translate_with};
#[path="study_layout.rs"] mod layout;
fn main() {
    let mut args = env::args().skip(1);
    let input = args.next().expect("input container");
    if input == "--hash" {
        for path in args {
            println!("{}", blake3::hash(&fs::read(path).unwrap()));
        }
        return;
    }
    let input = fs::read(input).unwrap();
    let profile = args.next().expect("RT options mode or options file");
    let options = profile.parse().map(hot_options).unwrap_or_else(|_| {
        parse_options(&fs::read_to_string(profile).unwrap()).expect("invalid captured Options")
    });
    let shader = translate_with(&input, options).unwrap();
    let layout = layout::layout(&[(&shader, Visibility::All)], true, true);
    let root = layout.root.for_stage(Visibility::All);
    let stem = PathBuf::from(env::var_os("STUDY_SSA").unwrap());
    let serialized = root.serialize();
    fs::write(stem.with_extension("root"), &serialized).unwrap();
    fs::write(stem.with_extension("layout"), format!("{:?}\n{}\n", root.params, root.samplers.len())).unwrap();
    fs::write(stem.with_extension("dxil"), with_root_signature(&shader.dxil, &serialized).unwrap()).unwrap();
    let keyed = stem.with_extension(format!("{}.ssa", blake3::hash(&shader.dxil).to_hex()));
    fs::rename(keyed, &stem).expect("no symbolic graph for the selected DXIL");
}

fn option_u32(value: &str) -> Option<Option<u32>> {
    if value == "None" {
        Some(None)
    } else {
        Some(Some(value.strip_prefix("Some(")?.strip_suffix(')')?.parse().ok()?))
    }
}

fn parse_options(text: &str) -> Option<Options> {
    let mut options = Options::default();
    let fields = text.trim().strip_prefix("Options { ")?.strip_suffix(" }")?;
    for field in fields.split(", ") {
        let (name, value) = field.split_once(": ")?;
        match name {
            // OPTION_FIELDS
            _ => return None,
        }
    }
    Some(options)
}

fn hot_options(mode: u32) -> Options {
    Options {
        fast_math: mode & 32 != 0,
        fast_flush: mode & 64 != 0,
        shader_clean: mode & (31 | 128 | 256),
        halves_exchange: true,
        halves_walk: true,
        halves_whole_wave: true,
        halves_local: true,
        halves_shared_lds: true,
        lds_rounds: true,
        host_wave32: true,
        narrow_waves: true,
        halves_exec_ballot: true,
        wide_loads: true,
        quad_swap: true,
        ..Default::default()
    }
}

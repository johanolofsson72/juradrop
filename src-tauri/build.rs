use std::path::{Path, PathBuf};

fn main() {
    link_ollama_runtime();
    tauri_build::build()
}

/// Ollama looks for its model runner in `lib/ollama` next to its executable.
/// The app bundle gets that directory from `bundle.macOS.files`; for
/// `tauri dev` and tests, where tauri-build copies the sidecar into the target
/// directory, a symlink gives the same layout.
#[cfg(unix)]
fn link_ollama_runtime() {
    let runtime =
        PathBuf::from(std::env::var("CARGO_MANIFEST_DIR").unwrap()).join("binaries/ollama-runtime");
    println!("cargo:rerun-if-changed={}", runtime.display());

    // OUT_DIR is <target>/<profile>/build/<pkg>-<hash>/out.
    let out_dir = std::env::var("OUT_DIR").unwrap();
    let Some(profile_dir) = Path::new(&out_dir).ancestors().nth(3) else {
        return;
    };
    let link = profile_dir.join("lib/ollama");
    if !runtime.is_dir() || link.read_link().is_ok_and(|target| target == runtime) {
        return;
    }
    let _ = std::fs::remove_file(&link);
    std::fs::create_dir_all(profile_dir.join("lib")).expect("create lib directory");
    std::os::unix::fs::symlink(&runtime, &link).expect("link the Ollama runtime");
}

#[cfg(not(unix))]
fn link_ollama_runtime() {}

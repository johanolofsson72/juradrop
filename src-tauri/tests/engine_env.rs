// Spec 049 — the bundled engine must start with the environment JuraDrop gives it.
//
// `OLLAMA_ORIGINS=127.0.0.1` (no scheme) made it panic at startup, so JuraDrop
// only worked on Macs that already ran an Ollama. Mocks cannot see that; this
// runs the real binary on a free port, with its own home and no models.

use std::path::Path;
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

use juradrop_lib::sidecar::manager::ENGINE_ENV;

#[tokio::test]
async fn bundled_engine_starts_with_our_environment() {
    let engine = Path::new(env!("CARGO_MANIFEST_DIR")).join("binaries/ollama-aarch64-apple-darwin");
    if !engine.exists() {
        eprintln!("skipped: run scripts/fetch-ollama.sh first");
        return;
    }
    let port = std::net::TcpListener::bind(("127.0.0.1", 0))
        .and_then(|l| l.local_addr())
        .expect("a free port")
        .port();
    let home = tempfile::tempdir().expect("tempdir");
    let mut child = Command::new(engine)
        .arg("serve")
        .envs(ENGINE_ENV)
        .env("OLLAMA_HOST", format!("127.0.0.1:{port}"))
        .env("OLLAMA_MODELS", home.path().join("models"))
        .env("HOME", home.path())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .expect("start the engine");

    let url = format!("http://127.0.0.1:{port}/api/tags");
    let deadline = Instant::now() + Duration::from_secs(20);
    let outcome = loop {
        if let Some(status) = child.try_wait().expect("engine status") {
            break Err(format!("the engine exited at once: {status}"));
        }
        if reqwest::get(&url)
            .await
            .is_ok_and(|r| r.status().is_success())
        {
            break Ok(());
        }
        if Instant::now() > deadline {
            break Err("no answer within 20 s".to_string());
        }
        tokio::time::sleep(Duration::from_millis(100)).await;
    };
    let _ = child.kill();
    let _ = child.wait();
    outcome.unwrap();
}

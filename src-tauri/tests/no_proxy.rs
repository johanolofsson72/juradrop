// Documents must reach only the engine on this Mac. reqwest follows HTTP_PROXY
// and the macOS web-proxy setting, also for 127.0.0.1, unless told not to.
// Own test binary: the proxy variable is process-wide.

use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Arc;

use juradrop_lib::sidecar::client::OllamaClient;
use juradrop_lib::sidecar::log_safe::Redacted;
use juradrop_lib::sidecar::manager::OllamaSidecar;
use tokio::io::{AsyncReadExt, AsyncWriteExt};

#[tokio::test]
async fn nothing_for_the_engine_goes_through_a_proxy() {
    let proxy = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let address = proxy.local_addr().unwrap();
    let hits = Arc::new(AtomicUsize::new(0));
    let seen = hits.clone();
    tokio::spawn(async move {
        while let Ok((mut socket, _)) = proxy.accept().await {
            seen.fetch_add(1, Ordering::SeqCst);
            let mut buf = [0u8; 4096];
            let _ = socket.read(&mut buf).await;
            let _ = socket
                .write_all(b"HTTP/1.1 200 OK\r\ncontent-length: 2\r\nconnection: close\r\n\r\n{}")
                .await;
        }
    });
    for name in ["HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"] {
        std::env::set_var(name, format!("http://{address}"));
    }
    for name in ["NO_PROXY", "no_proxy"] {
        std::env::remove_var(name);
    }

    // Port 9 has no listener, so only a proxy could answer.
    let client = OllamaClient::with_base_url("http://127.0.0.1:9".into());
    let _ = client.list_tags().await;
    assert_eq!(hits.load(Ordering::SeqCst), 0, "model list used the proxy");
    let _ = client
        .generate("m", Redacted::new("hemligt avtal".to_string()))
        .await;
    assert_eq!(hits.load(Ordering::SeqCst), 0, "a document used the proxy");
    let _ = client.pull("m", |_| {}).await;
    assert_eq!(hits.load(Ordering::SeqCst), 0, "model pull used the proxy");
    let sidecar = OllamaSidecar::new();
    let _ = sidecar.external_ollama_reachable().await;
    let _ = sidecar
        .wait_ready(std::time::Duration::from_millis(300))
        .await;
    assert_eq!(hits.load(Ordering::SeqCst), 0, "readiness used the proxy");
}

use std::env;
use std::fs::OpenOptions;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};
use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};
use tauri_plugin_shell::process::{CommandChild, CommandEvent};
use tauri_plugin_shell::ShellExt;

struct SidecarState(Mutex<Option<CommandChild>>);

fn allocate_free_port() -> u16 {
    TcpListener::bind("127.0.0.1:0")
        .expect("failed to bind ephemeral port")
        .local_addr()
        .expect("failed to read local addr")
        .port()
}

fn check_backend_health(port: u16) -> bool {
    let Ok(addr) = format!("127.0.0.1:{}", port).parse() else {
        return false;
    };
    let Ok(mut stream) = TcpStream::connect_timeout(&addr, Duration::from_millis(250)) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(Duration::from_millis(500)));
    let _ = stream.set_write_timeout(Some(Duration::from_millis(500)));
    let req = format!(
        "GET /api/health HTTP/1.1\r\nHost: 127.0.0.1:{}\r\nConnection: close\r\n\r\n",
        port
    );
    if stream.write_all(req.as_bytes()).is_err() {
        return false;
    }
    let mut buf = [0u8; 256];
    match stream.read(&mut buf) {
        Ok(n) if n > 0 => {
            let head = String::from_utf8_lossy(&buf[..n]);
            head.starts_with("HTTP/1.1 200") || head.starts_with("HTTP/1.0 200")
        }
        _ => false,
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let port = allocate_free_port();
    let init_js = format!(
        "window.__MGIXLAB_API_BASE__ = 'http://127.0.0.1:{0}'; window.__MGIXLAB_WS_BASE__ = 'ws://127.0.0.1:{0}';",
        port
    );

    let app = tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .setup(move |app| {
            let sidecar_cmd = app
                .shell()
                .sidecar("mgixlab-server")
                .expect("failed to create mgixlab-server sidecar command")
                .args(["--host", "127.0.0.1", "--port", &port.to_string()]);

            let (mut rx, child) = sidecar_cmd
                .spawn()
                .expect("failed to spawn mgixlab-server sidecar");
            app.manage(SidecarState(Mutex::new(Some(child))));

            let log_path = env::temp_dir().join("mgixlab-sidecar.log");
            tauri::async_runtime::spawn(async move {
                while let Some(event) = rx.recv().await {
                    if let Ok(mut f) = OpenOptions::new()
                        .create(true)
                        .append(true)
                        .open(&log_path)
                    {
                        match event {
                            CommandEvent::Stdout(line) => {
                                let _ = writeln!(f, "[OUT] {}", String::from_utf8_lossy(&line));
                            }
                            CommandEvent::Stderr(line) => {
                                let _ = writeln!(f, "[ERR] {}", String::from_utf8_lossy(&line));
                            }
                            _ => {}
                        }
                    }
                }
            });

            let deadline = Instant::now() + Duration::from_secs(20);
            while Instant::now() < deadline {
                if check_backend_health(port) {
                    break;
                }
                thread::sleep(Duration::from_millis(150));
            }

            WebviewWindowBuilder::new(app, "main", WebviewUrl::default())
                .title("MGIXLAB")
                .inner_size(8e+02, 6e+02)
                .initialization_script(&init_js)
                .build()?;

            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    app.run(|app_handle, event| {
        if let tauri::RunEvent::Exit = event {
            if let Some(state) = app_handle.try_state::<SidecarState>() {
                if let Ok(mut guard) = state.0.lock() {
                    if let Some(child) = guard.take() {
                        let _ = child.kill();
                    }
                }
            }
        }
    });
}

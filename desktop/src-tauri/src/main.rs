#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::env;
use std::fs;
use std::net::TcpListener;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};

use tauri::{Manager, RunEvent, WebviewUrl, WebviewWindowBuilder};

struct BackendState {
    child: Mutex<Option<Child>>,
    #[cfg(windows)]
    job: Mutex<Option<JobHandle>>,
}

#[cfg(windows)]
struct JobHandle(windows_sys::Win32::Foundation::HANDLE);

#[cfg(windows)]
unsafe impl Send for JobHandle {}
#[cfg(windows)]
unsafe impl Sync for JobHandle {}

fn free_port() -> u16 {
    TcpListener::bind("127.0.0.1:0")
        .and_then(|listener| listener.local_addr())
        .map(|addr| addr.port())
        .unwrap_or(8000)
}

fn data_dir() -> PathBuf {
    if cfg!(windows) {
        let base = env::var_os("APPDATA")
            .map(PathBuf::from)
            .unwrap_or_else(|| dirs_fallback().join("AppData").join("Roaming"));
        base.join("LunaAI")
    } else if cfg!(target_os = "macos") {
        dirs_fallback()
            .join("Library")
            .join("Application Support")
            .join("LunaAI")
    } else {
        env::var_os("XDG_DATA_HOME")
            .map(PathBuf::from)
            .unwrap_or_else(|| dirs_fallback().join(".local").join("share"))
            .join("luna-ai")
    }
}

fn dirs_fallback() -> PathBuf {
    env::var_os("HOME")
        .or_else(|| env::var_os("USERPROFILE"))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."))
}

fn sidecar_path() -> PathBuf {
    let exe = env::current_exe().unwrap_or_else(|_| PathBuf::from("."));
    let dir = exe.parent().map(PathBuf::from).unwrap_or_else(|| PathBuf::from("."));
    let name = if cfg!(windows) {
        "luna-backend.exe"
    } else {
        "luna-backend"
    };
    let beside_exe = dir.join(name);
    if beside_exe.exists() {
        return beside_exe;
    }
    dir.join("binaries").join(name)
}

fn wait_for_health(port: u16) -> bool {
    let url = format!("http://127.0.0.1:{port}/api/health");
    let deadline = Instant::now() + Duration::from_secs(45);
    while Instant::now() < deadline {
        if ureq::get(&url).timeout(Duration::from_secs(2)).call().is_ok() {
            return true;
        }
        thread::sleep(Duration::from_millis(250));
    }
    false
}

#[cfg(windows)]
fn attach_kill_on_close_job(child: &Child) -> Option<JobHandle> {
    use std::os::windows::io::AsRawHandle;
    use windows_sys::Win32::Foundation::HANDLE;
    use windows_sys::Win32::System::JobObjects::{
        AssignProcessToJobObject, CreateJobObjectW, JobObjectExtendedLimitInformation,
        SetInformationJobObject, JOBOBJECT_EXTENDED_LIMIT_INFORMATION, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
    };

    unsafe {
        let job = CreateJobObjectW(std::ptr::null(), std::ptr::null());
        if job.is_null() {
            return None;
        }
        let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        let ok = SetInformationJobObject(
            job,
            JobObjectExtendedLimitInformation,
            &info as *const _ as *const _,
            std::mem::size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
        );
        if ok == 0 {
            return None;
        }
        let process = child.as_raw_handle() as HANDLE;
        if AssignProcessToJobObject(job, process) == 0 {
            return None;
        }
        Some(JobHandle(job))
    }
}

fn spawn_backend(port: u16) -> Child {
    let data = data_dir();
    let _ = fs::create_dir_all(&data);
    let sidecar = sidecar_path();
    let mut command = if sidecar.exists() {
        Command::new(sidecar)
    } else {
        let mut fallback = Command::new(if cfg!(windows) { "python" } else { "python3" });
        fallback.arg("-m").arg("uvicorn").arg("app.main:app");
        fallback
    };
    command
        .arg("--host")
        .arg("127.0.0.1")
        .arg("--port")
        .arg(port.to_string())
        .env("LUNA_DATA_DIR", data)
        .env("LUNA_PORT", port.to_string())
        .env("LUNA_DESKTOP", "true")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    command.spawn().expect("failed to start Luna backend")
}

fn shutdown_backend(state: &BackendState) {
    if let Ok(mut guard) = state.child.lock() {
        if let Some(mut child) = guard.take() {
            let _ = child.kill();
            let _ = child.wait();
        }
    }
}

fn main() {
    let port = free_port();
    let child = spawn_backend(port);
    #[cfg(windows)]
    let job = attach_kill_on_close_job(&child);

    let state = BackendState {
        child: Mutex::new(Some(child)),
        #[cfg(windows)]
        job: Mutex::new(job),
    };

    tauri::Builder::default()
        .manage(state)
        .setup(move |app| {
            if !wait_for_health(port) {
                eprintln!("Luna backend did not become ready");
            }
            let url = format!("http://127.0.0.1:{port}");
            if app.get_webview_window("main").is_none() {
                WebviewWindowBuilder::new(app, "main", WebviewUrl::External(url.parse().unwrap()))
                    .title("Luna AI")
                    .inner_size(1280.0, 820.0)
                    .min_inner_size(960.0, 640.0)
                    .center()
                    .build()?;
            } else if let Some(window) = app.get_webview_window("main") {
                let _ = window.navigate(url.parse().unwrap());
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while running Luna AI")
        .run(|app, event| {
            if matches!(event, RunEvent::Exit | RunEvent::ExitRequested { .. }) {
                if let Some(state) = app.try_state::<BackendState>() {
                    shutdown_backend(&state);
                }
            }
        });
}

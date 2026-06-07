use std::fs;
use std::path::PathBuf;
use std::time::SystemTime;

pub fn get_local_db_path() -> PathBuf {
    let local_app_data = std::env::var("LOCALAPPDATA")
        .map(PathBuf::from)
        .unwrap_or_else(|_| {
            let home = std::env::var("USERPROFILE")
                .or_else(|_| std::env::var("HOME"))
                .unwrap_or_else(|_| ".".to_string());
            PathBuf::from(home)
        });
    let dir = local_app_data.join("Cerebrum_IA");
    if !dir.exists() {
        fs::create_dir_all(&dir).ok();
    }
    dir.join("spaced_repetition.db")
}

pub fn get_gdrive_db_path() -> Option<PathBuf> {
    let mut check_dirs = Vec::new();
    if let Ok(exe) = std::env::current_exe() {
        check_dirs.push(exe);
    }
    if let Ok(cwd) = std::env::current_dir() {
        check_dirs.push(cwd);
    }

    for mut path in check_dirs {
        for _ in 0..10 {
            let instance_dir = path.join("instance");
            if instance_dir.is_dir() {
                let db_path = instance_dir.join("spaced_repetition.db");
                return Some(db_path);
            }
            if let Some(parent) = path.parent() {
                path = parent.to_path_buf();
            } else {
                break;
            }
        }
    }

    // Fallback path
    let fallback = PathBuf::from(r"H:\Meu Drive\Pedro - CDSID\Banco do Brasil\Cerebrum_IA\instance\spaced_repetition.db");
    if let Some(parent) = fallback.parent() {
        if parent.exists() {
            return Some(fallback);
        }
    }
    
    None
}

pub fn sync_down() -> Result<(), String> {
    let local_path = get_local_db_path();
    let gdrive_path = match get_gdrive_db_path() {
        Some(path) => path,
        None => return Err("Google Drive instance directory not found".to_string()),
    };

    println!("[Sync] Local path: {:?}", local_path);
    println!("[Sync] Google Drive path: {:?}", gdrive_path);

    if !gdrive_path.exists() {
        println!("[Sync] Google Drive database file does not exist. Skipping sync down.");
        return Ok(());
    }

    if !local_path.exists() {
        println!("[Sync] Local database does not exist. Copying from Google Drive...");
        fs::copy(&gdrive_path, &local_path)
            .map_err(|e| format!("Failed to copy DB from GDrive: {}", e))?;
        println!("[Sync] Database copied successfully.");
        return Ok(());
    }

    // Both exist, compare modified times
    let local_meta = fs::metadata(&local_path)
        .map_err(|e| format!("Failed to read local metadata: {}", e))?;
    let gdrive_meta = fs::metadata(&gdrive_path)
        .map_err(|e| format!("Failed to read GDrive metadata: {}", e))?;

    let local_mod = local_meta.modified().unwrap_or(SystemTime::UNIX_EPOCH);
    let gdrive_mod = gdrive_meta.modified().unwrap_or(SystemTime::UNIX_EPOCH);

    if gdrive_mod > local_mod {
        println!("[Sync] Google Drive database is newer. Syncing down...");
        let temp_path = local_path.with_extension("db.tmp");
        if let Err(_) = fs::copy(&gdrive_path, &temp_path) {
            fs::copy(&gdrive_path, &local_path)
                .map_err(|e| format!("Failed to copy DB directly: {}", e))?;
        } else {
            if let Err(_) = fs::rename(&temp_path, &local_path) {
                fs::copy(&gdrive_path, &local_path)
                    .map_err(|e| format!("Failed to copy DB directly after rename fail: {}", e))?;
                fs::remove_file(&temp_path).ok();
            }
        }
        println!("[Sync] Local database updated from Google Drive.");
    } else {
        println!("[Sync] Local database is up to date or newer. No sync down needed.");
    }

    Ok(())
}

pub fn sync_up() -> Result<(), String> {
    let local_path = get_local_db_path();
    let gdrive_path = match get_gdrive_db_path() {
        Some(path) => path,
        None => return Err("Google Drive instance directory not found".to_string()),
    };

    if !local_path.exists() {
        println!("[Sync] Local database does not exist. Nothing to sync up.");
        return Ok(());
    }

    println!("[Sync] Syncing local changes up to Google Drive...");
    if let Some(parent) = gdrive_path.parent() {
        fs::create_dir_all(parent).ok();
    }
    
    let temp_gdrive_path = gdrive_path.with_extension("db.tmp");
    if let Err(_) = fs::copy(&local_path, &temp_gdrive_path) {
        fs::copy(&local_path, &gdrive_path)
            .map_err(|e| format!("Failed to copy DB directly: {}", e))?;
    } else {
        if let Err(_) = fs::rename(&temp_gdrive_path, &gdrive_path) {
            fs::copy(&local_path, &gdrive_path)
                .map_err(|e| format!("Failed to copy DB directly after rename fail: {}", e))?;
            fs::remove_file(&temp_gdrive_path).ok();
        }
    }
    println!("[Sync] Google Drive database updated successfully.");

    Ok(())
}

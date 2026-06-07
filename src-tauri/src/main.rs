// Prevents additional console window on Windows in release, DO NOT REMOVE!! - Rebuild 23:17
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
  app_lib::run();
}

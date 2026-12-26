use std::thread;
fn main() {
    let owner = String::from("borrowed");
    let view = &owner;
    let worker = thread::spawn(move || view.len()); // E0597: move captures the reference, not its owner.
    worker.join().unwrap(); // This join does not change spawn's static-lifetime API.
}

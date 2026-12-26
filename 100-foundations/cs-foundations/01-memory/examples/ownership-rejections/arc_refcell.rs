use std::cell::RefCell;
use std::sync::Arc;
use std::thread;
fn main() {
    let value = Arc::new(RefCell::new(7));
    thread::spawn(move || *value.borrow_mut() += 1).join().unwrap(); // E0277: RefCell is not Sync.
}

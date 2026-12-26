use std::rc::Rc;
use std::thread;
fn main() {
    let value = Rc::new(7);
    thread::spawn(move || println!("{value}")).join().unwrap(); // E0277: Rc is not Send.
}

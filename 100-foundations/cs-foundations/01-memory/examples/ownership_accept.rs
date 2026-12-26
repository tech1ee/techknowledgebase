use std::cell::RefCell;
use std::rc::Rc;
use std::sync::{Arc, Mutex};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

struct Counted { drops: Arc<AtomicUsize> }
impl Drop for Counted {
    fn drop(&mut self) { self.drops.fetch_add(1, Ordering::SeqCst); }
}
fn inspect(value: &str) -> usize { value.len() }
fn change(value: &mut String) { value.push('!'); }
fn main() {
    if std::env::args().any(|x| x == "--refcell-conflict") {
        let cell = RefCell::new(7);
        let read = cell.borrow();
        let _write = cell.borrow_mut(); // Deliberate runtime borrowing panic.
        drop(read);
        return;
    }
    let mut checks = Vec::new();
    let mut check = |ok: bool, message: &'static str| { assert!(ok, "{message}"); checks.push(message); };
    let first = String::from("owned");
    let mut second = first;
    check(inspect(&second) == 5, "move transfers owned value; shared borrow does not consume it");
    let a = &second;
    let b = &second;
    check(a.len() == b.len(), "overlapping shared read borrows are accepted");
    change(&mut second); // Prior shared borrows have no remaining uses.
    check(second == "owned!", "exclusive borrow accepted after prior shared uses end");

    let mut values = [1, 2, 3, 4];
    thread::scope(|scope| {
        let (left, right) = values.split_at_mut(2);
        scope.spawn(move || left[0] += 10);
        scope.spawn(move || right[0] += 20);
    });
    check(values == [11, 2, 23, 4], "scoped workers borrow disjoint caller storage and finish before scope returns");

    let cell = RefCell::new(10);
    let read = cell.borrow();
    check(cell.try_borrow_mut().is_err(), "interior mutability rejects conflicting dynamic borrow");
    drop(read);
    *cell.borrow_mut() += 5;
    check(*cell.borrow() == 15, "dynamic mutable borrow succeeds after shared guard release");

    let owned = Rc::new(String::from("shared"));
    let weak = Rc::downgrade(&owned);
    let cloned = Rc::clone(&owned);
    check(Rc::strong_count(&owned) == 2, "public Rc API observes two strong owners");
    drop(cloned);
    check(Rc::strong_count(&owned) == 1, "dropping clone releases one owner");
    drop(owned);
    check(weak.upgrade().is_none(), "weak Rc handle cannot revive released payload");

    let shared = Arc::new(Mutex::new(Vec::new()));
    let handles: Vec<_> = (0..2).map(|number| {
        let view = Arc::clone(&shared);
        thread::spawn(move || view.lock().unwrap().push(number))
    }).collect();
    for handle in handles { handle.join().unwrap(); }
    let mut observed = shared.lock().unwrap().clone();
    observed.sort_unstable();
    check(observed == vec![0, 1], "Arc ownership plus Mutex protects shared mutation across joined workers");

    let drops = Arc::new(AtomicUsize::new(0));
    {
        let resource = Counted { drops: Arc::clone(&drops) };
        check(resource.drops.load(Ordering::SeqCst) == 0, "Drop has not run while guard remains owned");
    }
    check(drops.load(Ordering::SeqCst) == 1, "normal scope exit runs guard Drop once");
    let forgotten_drops = Arc::new(AtomicUsize::new(0));
    let forgotten = Counted { drops: Arc::clone(&forgotten_drops) };
    std::mem::forget(forgotten); // Tiny intentional retained allocation, process-local.
    check(forgotten_drops.load(Ordering::SeqCst) == 0 && Arc::strong_count(&forgotten_drops) == 2,
          "safe forget permits retention and does not guarantee destructor execution");
    println!("{{\"checks\":{},\"assertions\":{:?},\"result\":\"OK\"}}", checks.len(), checks);
}

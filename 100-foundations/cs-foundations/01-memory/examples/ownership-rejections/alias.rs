fn main() {
    let mut value = String::from("value");
    let first = &mut value;
    let second = &mut value;
    println!("{first}{second}"); // E0499: overlapping live mutable borrows.
}

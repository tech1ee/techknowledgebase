fn main() {
    let first = String::from("value");
    let _second = first;
    println!("{first}"); // E0382: moved owner cannot still be used.
}

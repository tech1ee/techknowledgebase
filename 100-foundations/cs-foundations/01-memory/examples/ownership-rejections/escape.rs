fn invalid<'a>() -> &'a str {
    let local = String::from("temporary");
    &local // E0515: annotation does not extend local allocation lifetime.
}
fn main() { let _view = invalid(); }

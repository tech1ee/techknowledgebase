; A phi selects an incoming value by the predecessor edge actually taken.
define i32 @choose_bonus(i1 %vip) {
entry:
  br i1 %vip, label %preferred, label %ordinary
preferred:
  br label %join
ordinary:
  br label %join
join:
  %bonus = phi i32 [ 20, %preferred ], [ 5, %ordinary ]
  ret i32 %bonus
}

define i32 @main() {
entry:
  %a = call i32 @choose_bonus(i1 true)
  %b = call i32 @choose_bonus(i1 false)
  %a_ok = icmp eq i32 %a, 20
  %b_ok = icmp eq i32 %b, 5
  %both = and i1 %a_ok, %b_ok
  %exit = select i1 %both, i32 0, i32 1
  ret i32 %exit
}

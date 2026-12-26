package refusal
// Expected to fail under -Werror: addition remains after the self-call.
tailrec fun pendingSum(n:Int):Long = if(n==0)0 else n.toLong()+pendingSum(n-1)

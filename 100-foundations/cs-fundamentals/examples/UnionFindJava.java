package unionfindpatterns;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

public final class UnionFindJava {
    private UnionFindJava() {}
    private static final class DSU {
        private final int[] parent, size;
        DSU(int n) {parent=new int[n];size=new int[n];for(int i=0;i<n;i++){parent[i]=i;size[i]=1;}}
        int find(int x) {
            int root=x;
            while(root!=parent[root])root=parent[root];
            while(x!=root){int next=parent[x];parent[x]=root;x=next;}
            return root;
        }
        void union(int x,int y) {
            int a=find(x),b=find(y);
            if(a==b)return;
            if(size[a]<size[b]){int t=a;a=b;b=t;}
            parent[b]=a;size[a]+=size[b];
        }
    }
    private static int compareSymbols(String a,String b) {
        int i=0,j=0;
        while(i<a.length()&&j<b.length()) {
            int x=a.codePointAt(i),y=b.codePointAt(j);
            if(x!=y)return Integer.compare(x,y);
            i+=Character.charCount(x);j+=Character.charCount(y);
        }
        return Integer.compare(a.length()-i,b.length()-j);
    }
    public static List<List<String>> accountsMerge(List<List<String>> accounts) {
        if(accounts==null)throw new IllegalArgumentException("accounts required");
        for(List<String> row:accounts) {
            if(row==null||row.isEmpty()||row.stream().anyMatch(s->s==null||s.isEmpty()))
                throw new IllegalArgumentException("nonempty name and email tokens required");
        }
        DSU uf=new DSU(accounts.size());Map<String,Integer> owner=new HashMap<>();
        for(int i=0;i<accounts.size();i++)for(int j=1;j<accounts.get(i).size();j++) {
            String email=accounts.get(i).get(j);Integer old=owner.putIfAbsent(email,i);
            if(old!=null)uf.union(i,old);
        }
        Map<Integer,List<Integer>> groups=new HashMap<>();
        List<List<Integer>> ordered=new ArrayList<>();
        for(int i=0;i<accounts.size();i++) {
            int root=uf.find(i);List<Integer> members=groups.get(root);
            if(members==null) {
                members=new ArrayList<>();groups.put(root,members);ordered.add(members);
            }
            members.add(i);
        }
        List<List<String>> result=new ArrayList<>();
        for(List<Integer> members:ordered) {
            String name=accounts.get(members.get(0)).get(0);Set<String> emails=new HashSet<>();
            for(int i:members) {
                List<String> row=accounts.get(i);
                if(!name.equals(row.get(0)))throw new IllegalArgumentException("conflicting names in shared-email component");
                emails.addAll(row.subList(1,row.size()));
            }
            List<String> values=new ArrayList<>(emails);values.sort(UnionFindJava::compareSymbols);
            values.add(0,name);result.add(List.copyOf(values));
        }
        return List.copyOf(result);
    }
}

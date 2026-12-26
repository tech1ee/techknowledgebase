"""Conservative declared Python import rules,not a security sandbox or full resolver."""
import ast,importlib.util

def inspect(sources,public,allowed):
    owners=set(public);issues=[];edges=set()
    for name,source in sources.items():
        parts=name.split('.');owner=parts[1]
        if owner not in owners:raise ValueError('source has undeclared owner')
        try:tree=ast.parse(source,filename=name)
        except SyntaxError as error:issues.append((name,error.lineno,'syntax'));continue
        targets=[]
        for node in ast.walk(tree):
            if isinstance(node,ast.Call) and ((isinstance(node.func,ast.Name) and node.func.id=='__import__') or (isinstance(node.func,ast.Attribute) and node.func.attr=='import_module')):
                issues.append((name,node.lineno,'dynamic_import_review'))
            if isinstance(node,ast.Import):targets.extend((alias.name,node.lineno,False) for alias in node.names)
            if isinstance(node,ast.ImportFrom):
                module=node.module or ''
                if node.level:
                    try:module=importlib.util.resolve_name('.'*node.level+module,name.rsplit('.',1)[0])
                    except ImportError:issues.append((name,node.lineno,'invalid_relative'));continue
                targets.extend((module+'.'+alias.name,node.lineno,alias.name=='*') for alias in node.names)
        for target,line,star in targets:
            path=target.split('.')
            if len(path)<2 or path[0]!='app':continue
            other=path[1]
            if other==owner:continue
            if other not in owners:issues.append((name,line,'unknown_owner'));continue
            edges.add((owner,other))
            if star:issues.append((name,line,'wildcard'))
            if not any(target==prefix or target.startswith(prefix+'.') for prefix in public[other]):issues.append((name,line,'private_import'))
            if other not in allowed.get(owner,set()):issues.append((name,line,'forbidden_dependency'))
    graph={owner:{b for a,b in edges if a==owner} for owner in owners}
    visiting=set();done=set()
    def visit(owner):
        if owner in visiting:return True
        if owner in done:return False
        visiting.add(owner)
        cycle=any(visit(other) for other in sorted(graph[owner]))
        visiting.remove(owner);done.add(owner);return cycle
    if any(visit(owner) for owner in sorted(owners)):issues.append(('<graph>',0,'cycle'))
    return sorted(issues),edges

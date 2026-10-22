def build_graph(text,url,brands,domain,obfuscation,cognitive):
    nodes=[];edges=[]
    def add(i,t,label,score=None): nodes.append({"id":i,"type":t,"label":label,**({"score":score} if score is not None else {})})
    add("message","MESSAGE","Input message")
    if text: add("cognitive","COGNITIVE","Psychological intent",cognitive)
    if url:
        add("url","URL",url); edges.append(["message","url"])
        if domain.get("domain"): add("domain","DOMAIN",domain["domain"]); edges.append(["url","domain"])
    for i,b in enumerate(brands.get("detected_brands",[])):
        add(f"brand{i}","BRAND",b); edges.append(["message",f"brand{i}"])
        if url: edges.append([f"brand{i}","url"])
    if obfuscation.get("score",0)>0: add("obfuscation","EVASION","Unicode/obfuscation",obfuscation["score"]); edges.append(["message","obfuscation"])
    return {"nodes":nodes,"edges":[{"source":a,"target":b} for a,b in edges]}

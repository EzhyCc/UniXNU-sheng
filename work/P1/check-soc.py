import sys,pathlib
sys.path.insert(0,str(pathlib.Path("work/mi6spro/scripts").resolve()))
import patch_adt as a
b=pathlib.Path("/tmp/p1-sheng07.adt").read_bytes()
r,end=a.parse_node(b,0)
assert end==len(b) and a.serialize_node(r)==b
p=next(n for n in r["children"] if a.get_name(n)=="product")
print("soc before:",dict(p["props"]).get("product-soc-name"))
def walk(n):
 for k,v in n["props"]:
  if k.startswith("darwinboot-memory"):print(k,int.from_bytes(v,"little"))
 for c in n["children"]:walk(c)
walk(r)
a.set_prop(p,"product-soc-name",b"Qualcomm Snapdragon 8 Gen 2\0")
out=a.serialize_node(r); assert a.parse_node(out,0)==(r,len(out))
pathlib.Path("work/P1/P07-soc-name.adt").write_bytes(out)

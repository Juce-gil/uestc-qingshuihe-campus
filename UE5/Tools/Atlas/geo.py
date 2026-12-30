# -*- coding: utf-8 -*-
from pathlib import Path
import math, sys, collections, xml.etree.ElementTree as ET
import numpy as np
from shapely.geometry import Polygon, Point, MultiPolygon, LineString, box
from shapely.ops import unary_union as union,polygonize
from shapely import affinity
import shapely as sh
base=Path(__file__).resolve().parent
root=ET.parse(base.parents[1]/'SourceAssets/Mapping/campus.osm').getroot()
def tags(w):
 return {a.get('k'):a.get('v') for a in w.iter('tag')}
def polygons(geom):
 if geom.is_empty:return
 if geom.geom_type=='Polygon':
  if geom.area>.01:yield geom
 elif hasattr(geom,'geoms'):
  for g in geom.geoms:yield from polygons(g)
def lines(g):
 if g.geom_type in ('LineString','LinearRing'): yield g
 elif hasattr(g,'geoms'):
  for a in g.geoms: yield from lines(a)
nodes={w.get('id'):((float(w.get('lon'))-103.928)*95745, (float(w.get('lat'))-30.753)*110865) for w in root.iter('node')}
ways={w.get('id'):[nodes[n.get('ref')] for n in w.iter('nd')] for w in root.iter('way')}
tagsById={w.get('id'):tags(w) for w in root if w.tag in ['way','relation']}
areas={i:Polygon(a).buffer(0) for i,a in ways.items() if len(a)>=4 and a[0]==a[-1]}
for w in root.iter('relation'):
 if tags(w).get('type')!='multipolygon':continue
 def parts(role):
  seq=[LineString(ways[m.get('ref')]) for m in w.iter('member') if m.get('role')==role and m.get('ref') in ways]
  return union(list(polygonize(seq))).buffer(0)
 g=parts('outer').difference(parts('inner'))
 if not g.is_empty:areas[w.get('id')]=g
campus=areas['544169854']

/* ELENA mechanical detail reconstruction; dimensions in mm, not a tooling release.
   BOPLA 1K5465.023.02 / WIZ850io manufacturer outline / HRO connector envelope; own parametric geometry. */
function capsuleProfile(w,h,cz){const r=h/2,a=w/2-r,p=[];for(let i=0;i<=24;i++){let t=-Math.PI/2+i*Math.PI/24;p.push([a+r*Math.cos(t),cz+r*Math.sin(t)])}for(let i=0;i<=24;i++){let t=Math.PI/2+i*Math.PI/24;p.push([-a+r*Math.cos(t),cz+r*Math.sin(t)])}return p;}
function meshUSB(parent,x,front,z,meta){
 // Original parametric reconstruction from connector dimensions, no imported third-party mesh.
 const group=new THREE.Group();group.position.set(x,front,z);parent.add(group);const shield=mat('#bec3c7',.82,.22),insulator=mat('#171c21'),pins=mat('#c5a45e',.7,.25);
 faceExtrusion(group,capsuleProfile(8.94,3.2,1.6),[capsuleProfile(8.3,2.6,1.6)],7.3,0,0,0,shield);
 box(group,7.8,1,2.8,0,7.25,.2,insulator);box(group,6.7,6.5,.65,0,4.0,1.275,insulator);
 for(const i of [0,3,4,5,6,7,8,11]){const xx=(i-5.5)*.5;box(group,.18,2.7,.03,xx,2.65,1.93,pins);box(group,.18,2.7,.03,xx,2.65,1.245,pins)}
 for(const xx of [-4.25,4.25])for(const yy of [1.2,5.8])box(group,.45,1.1,1.15,xx,yy,-.9,shield);
 for(const xx of [-2.7,2.7])box(group,.6,1.4,.025,xx,4,3.205,mat('#78838a',.6,.3));
 group.traverse(o=>{if(o.isMesh){o.userData=meta;selectables.push(o)}});return group;
}

function tubeBetween(parent,a,b,r,material){const av=new THREE.Vector3(...a),bv=new THREE.Vector3(...b),v=bv.clone().sub(av);const o=new THREE.Mesh(new THREE.CylinderGeometry(r,r,v.length(),10),material);o.position.copy(av.add(bv).multiplyScalar(.5));o.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),v.normalize());parent.add(o);return o;}
function faceExtrusion(parent,outer,holes,depth,x,y,z,material){const s=new THREE.Shape();outer.forEach((p,i)=>i?s.lineTo(p[0],-p[1]):s.moveTo(p[0],-p[1]));s.closePath();for(const outline of holes){const p=new THREE.Path();outline.forEach((a,i)=>i?p.lineTo(a[0],-a[1]):p.moveTo(a[0],-a[1]));p.closePath();s.holes.push(p)}const g=new THREE.ExtrudeGeometry(s,{depth,bevelEnabled:false});g.rotateX(-Math.PI/2);const o=new THREE.Mesh(g,material);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=false;parent.add(o);return o;}
function meshWiz(parent,x,y,z,meta){
 const g=new THREE.Group();g.position.set(x,y,z);parent.add(g);const pcbmat=mat('#155b48'),shield=mat('#bfc3c5',.82,.25),plastic=mat('#101619'),contact=mat('#c5a357',.72,.23);shield.side=THREE.DoubleSide;
 box(g,23,25,1.6,0,0,3.2,pcbmat);for(const xx of [-10.16,10.16]){box(g,2.4,15.2,2.3,xx,0,.9,dark);for(let i=0;i<6;i++)box(g,.64,.64,5.6,xx,-6.1+i*2.54,-1.7,contact)}
 const front=-15.2,bottom=4.8,depth=21.4,w=16,h=13.2;box(g,w-.6,depth-10,h-.5,0,front+10+(depth-10)/2,bottom+.25,plastic);
 // Four shield walls and a cut-out metal front. The opening is genuinely recessed.
 box(g,w,.28,h,0,front+depth,bottom,shield);box(g,.3,depth,h,-w/2+.15,front+depth/2,bottom,shield);box(g,.3,depth,h,w/2-.15,front+depth/2,bottom,shield);box(g,w,depth,.3,0,front+depth/2,bottom+h-.3,shield);box(g,w,depth,.3,0,front+depth/2,bottom,shield);
 const outer=[[-8,0],[8,0],[8,h],[-8,h]],opening=[[-6.1,10.9],[6.1,10.9],[6.1,3.4],[3.3,3.4],[3.3,1.7],[-3.3,1.7],[-3.3,3.4],[-6.1,3.4]];faceExtrusion(g,outer,[opening],.3,0,front,bottom,shield);
 faceExtrusion(g,[[-7.6,.4],[7.6,.4],[7.6,12.8],[-7.6,12.8]],[opening],.7,0,front+.32,bottom,plastic);
 box(g,12.2,8.0,.6,0,front+5,bottom+3.1,plastic);box(g,6.6,4,.5,0,front+4,bottom+1.3,plastic);
 // Eight distinct sprung contacts and molded guide comb.
 for(let i=0;i<8;i++){const xx=(i-3.5)*1.02;tubeBetween(g,[xx,front+1.1,bottom+10.25],[xx,front+7.6,bottom+6.6],.115,contact);tubeBetween(g,[xx,front+7.6,bottom+6.6],[xx,front+10,bottom+7.1],.115,contact);box(g,.35,1.2,2.2,xx+.4,front+9,bottom+8.6,plastic)}
 // Latch recess, shielding fingers, LED lenses and stamped seams.
 for(const xx of [-7.05,7.05]){box(g,.7,.42,2.2,xx,front+.06,bottom+9.4,mat(xx<0?'#64b66a':'#d5bb40',.05,.25));for(const zz of [3.7,8.1])box(g,.55,2.6,.3,xx*1.12,front+2.5,bottom+zz,shield)}
 for(const xx of [-5.8,5.8])box(g,.32,6.5,.04,xx,front+8,bottom+h+.01,mat('#78858a',.6,.35));
 box(g,2.6,1.5,.06,0,front+2.0,bottom+h+.01,mat('#78858a',.6,.35));
 g.traverse(o=>{if(o.isMesh){o.userData=meta;selectables.push(o)}});return g;
}
function conformPrintedLid(lid){
 const curve=y=>-1.2*Math.pow(y/20.575,2);
 lid.traverse(o=>{if(!o.isMesh||o.geometry.type!=='PlaneGeometry'||o.position.z<65)return;const p=o.geometry.attributes.position;for(let i=0;i<p.count;i++)p.setZ(i,curve(p.getY(i)+o.position.y));p.needsUpdate=true;o.geometry.computeVertexNormals();o.position.z=65.24;});
}
function stockTerminalWindows(shell,s,b){
 const count=s.outer>200?3:1,width=s.outer>200?64:Math.min(96,s.outer-7),gap=s.outer>200?(s.outer-7-3*width)/2:0;
 let intervals=[];for(let i=0;i<count;i++){const x0=-s.outer/2+3.5+i*(width+gap);intervals.push([x0,x0+width])}
 let closed=[],cursor=-s.outer/2+1.6;for(const [a,z] of intervals){if(a>cursor)closed.push([cursor,a]);cursor=z}if(cursor<s.outer/2-1.6)closed.push([cursor,s.outer/2-1.6]);
 for(const sign of [-1,1]){
  // Bottom web; USB-C needs a local notch down to Z=8.5 at the front.
  if(b==='Z'&&sign<0){const u=-65.1;box(shell,u-5.8-(-s.outer/2+1.6),1.6,3.6,(-s.outer/2+1.6+u-5.8)/2,sign*44.1,6.6,caseMat.clone());box(shell,s.outer/2-1.6-(u+5.8),1.6,3.6,(s.outer/2-1.6+u+5.8)/2,sign*44.1,6.6,caseMat.clone());box(shell,11.6,1.6,1.9,u,sign*44.1,6.6,caseMat.clone())}
  else box(shell,s.outer-3.2,1.6,3.6,0,sign*44.1,6.6,caseMat.clone());
  for(const [a,z] of closed){const hit=b==='Z'&&sign<0&&a<(-33.1+9)&&z>(-33.1-9);const hh=hit?3.6:14.8;box(shell,z-a,1.6,hh,(a+z)/2,sign*44.1,10.2,caseMat.clone());if(!hit)box(shell,z-a,12.3,1.6,(a+z)/2,sign*37.15,23.4,caseMat.clone())}
 }
}
function fineCurvedCap(plate){
 let g=new THREE.ExtrudeGeometry(plate,{depth:2,bevelEnabled:false,curveSegments:32}).toNonIndexed(),p=g.attributes.position;const out=[];
 function tri(a,b,c,depth){const ab=a.distanceToSquared(b),bc=b.distanceToSquared(c),ca=c.distanceToSquared(a);if(Math.max(ab,bc,ca)<=64||depth>7){for(const v of [a,b,c])out.push(v.x,v.y,v.z-1.2*Math.pow(v.y/20.575,2));return}const d=a.clone().add(b).multiplyScalar(.5),e=b.clone().add(c).multiplyScalar(.5),f=c.clone().add(a).multiplyScalar(.5);tri(a,d,f,depth+1);tri(d,b,e,depth+1);tri(f,e,c,depth+1);tri(d,e,f,depth+1)}
 for(let i=0;i<p.count;i+=3)tri(new THREE.Vector3().fromBufferAttribute(p,i),new THREE.Vector3().fromBufferAttribute(p,i+1),new THREE.Vector3().fromBufferAttribute(p,i+2),0);const n=new THREE.BufferGeometry();n.setAttribute('position',new THREE.Float32BufferAttribute(out,3));n.computeVertexNormals();return n;
}
function housingRibs(base,shell,s){
 for(let x=-s.outer/2+8;x<s.outer/2-5;x+=5.08)for(const y of [-20.8,20.8])box(shell,.65,1.3,9.5,x,y,50.7,caseMat.clone());
 const xs=s.outer>200?[-35.5,35.5]:[];for(const x of xs)box(shell,1.2,41.6,15.2,x,0,46,caseMat.clone());
 for(const x of [-s.outer/2+8.4,s.outer/2-8.4])for(const y of [-17.4,17.4]){cylinder(base,2.85,1.6,x,y,6.6,caseMat);cylinder(base,1.15,.12,x,y,8.2,mat('#78858a'))}
 for(const x of [-s.outer/2+9,s.outer/2-9]){box(base,9,2,2,x,-18,1.2,baseMat);box(base,9,2,2,x,18,1.2,baseMat)}
}

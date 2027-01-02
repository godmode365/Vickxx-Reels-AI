import * as THREE from "/node_modules/three/build/three.module.js";
import { RoundedBoxGeometry } from "/node_modules/three/examples/jsm/geometries/RoundedBoxGeometry.js";

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x111b36);
scene.fog = new THREE.Fog(0x111b36, 14, 38);
const camera = new THREE.PerspectiveCamera(42, 540/960, 0.1, 100);
const renderer = new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:true});
renderer.setSize(540,960); renderer.setPixelRatio(1);
renderer.shadowMap.enabled=true; renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.outputColorSpace=THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
scene.add(new THREE.HemisphereLight(0xc7e4ff,0x3d2740,2.0));
const key = new THREE.DirectionalLight(0xffe0a8,3.2); key.position.set(-5,9,8); key.castShadow=true; scene.add(key);
const fill = new THREE.PointLight(0x48aaff,35,22); fill.position.set(4,4,4); scene.add(fill);
const mat=(color,roughness=.72,metalness=0)=>new THREE.MeshStandardMaterial({color,roughness,metalness});
const floorMat=mat(0x243047);
function box(parent,w,h,d,m,x,y,z){const o=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;parent.add(o);return o}
function roundBox(parent,w,h,d,m,x,y,z,r=.13){const o=new THREE.Mesh(new RoundedBoxGeometry(w,h,d,3,Math.min(r,w/3,h/3,d/3)),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;parent.add(o);return o}
const ground=box(scene,50,.4,50,floorMat,0,-.25,0);
const hero=new THREE.Group(); hero.position.set(0,0,0); scene.add(hero);
const skin=mat(0xa96b45), shirt=mat(0x176b78), pants=mat(0x273b64), boots=mat(0x392b2b), hair=mat(0x171a24), white=mat(0xffffff), dark=mat(0x17131b), gold=mat(0xf4bd4f,0.3,.5), capeMat=mat(0x8d2436);
const torso=roundBox(hero,1.28,1.38,.78,shirt,0,1.55,0,.2);
const cape=roundBox(hero,1.42,1.72,.16,capeMat,0,1.48,-.53,.12);cape.rotation.x=-.08;
const head=roundBox(hero,1.28,1.2,1.12,skin,0,2.87,0,.22);
roundBox(hero,1.3,.28,1.14,hair,0,3.48,-.01,.12);
roundBox(hero,.48,.30,1.12,hair,-.42,3.35,0,.12);
roundBox(hero,.38,.22,.28,hair,.48,3.34,.35,.10);
const eyeL=roundBox(hero,.19,.22,.09,white,-.27,2.98,.58,.07), eyeR=roundBox(hero,.19,.22,.09,white,.27,2.98,.58,.07);
const pupilL=roundBox(hero,.085,.13,.045,dark,-.25,2.97,.65,.025), pupilR=roundBox(hero,.085,.13,.045,dark,.29,2.97,.65,.025);
const browL=roundBox(hero,.28,.075,.08,hair,-.27,3.16,.61,.035), browR=roundBox(hero,.28,.075,.08,hair,.27,3.16,.61,.035);
const mouth=roundBox(hero,.34,.065,.07,dark,0,2.62,.59,.025);
const tearMat=new THREE.MeshStandardMaterial({color:0x59caff,emissive:0x248dff,emissiveIntensity:1.2});
const tear=roundBox(hero,.08,.22,.08,tearMat,.43,2.76,.64,.035); tear.visible=false;
const armPivotL=new THREE.Group(),armPivotR=new THREE.Group();armPivotL.position.set(-.78,2.02,0);armPivotR.position.set(.78,2.02,0);hero.add(armPivotL,armPivotR);
roundBox(armPivotL,.38,1.0,.42,skin,0,-.48,0,.15);roundBox(armPivotR,.38,1.0,.42,skin,0,-.48,0,.15);
const legPivotL=new THREE.Group(),legPivotR=new THREE.Group();legPivotL.position.set(-.34,.85,0);legPivotR.position.set(.34,.85,0);hero.add(legPivotL,legPivotR);
roundBox(legPivotL,.44,.88,.48,pants,0,-.43,0,.13);roundBox(legPivotR,.44,.88,.48,pants,0,-.43,0,.13);
roundBox(legPivotL,.52,.24,.64,boots,0,-.94,.05,.08);roundBox(legPivotR,.52,.24,.64,boots,0,-.94,.05,.08);
const emblem=roundBox(hero,.34,.34,.09,gold,0,1.62,.44,.07);
const hammer=new THREE.Group(); scene.add(hammer);
box(hammer,.18,1.0,.18,mat(0x8a542c),0,.5,0); box(hammer,.9,.4,.38,mat(0x657487,.25,.7),0,1.05,0);
hammer.position.set(2.0,.0,0); hammer.rotation.z=-.6;
const rainGeo=new THREE.BufferGeometry(); const rainCount=260; const rainPos=new Float32Array(rainCount*6);
for(let i=0;i<rainCount;i++){const x=(Math.random()-.5)*19,y=Math.random()*14,z=(Math.random()-.5)*12,k=i*6;rainPos[k]=x;rainPos[k+1]=y;rainPos[k+2]=z;rainPos[k+3]=x-.10;rainPos[k+4]=y-.48;rainPos[k+5]=z;}
rainGeo.setAttribute("position",new THREE.BufferAttribute(rainPos,3));
const rain=new THREE.LineSegments(rainGeo,new THREE.LineBasicMaterial({color:0x9bdcff,transparent:true,opacity:.9})); scene.add(rain); rain.visible=false;
const sparks=new THREE.Group(); scene.add(sparks);
for(let i=0;i<90;i++){const s=new THREE.Mesh(new THREE.SphereGeometry(.035,6,6),new THREE.MeshBasicMaterial({color:i%3?0x6eeaff:0xffe38a}));sparks.add(s);s.userData.phase=Math.random()*6.28;s.userData.radius=1.2+Math.random()*1.7;}
const lightning=new THREE.Group();scene.add(lightning);
const boltMat=new THREE.LineBasicMaterial({color:0xc8f7ff});
for(let b=0;b<3;b++){const pts=[];let x=(b-1)*3.1;pts.push(new THREE.Vector3(x,8,1.7));for(let k=0;k<8;k++)pts.push(new THREE.Vector3(x+(Math.random()-.5)*1.15,8-k*.72,1.7));const geo=new THREE.BufferGeometry().setFromPoints(pts);lightning.add(new THREE.Line(geo,boltMat));}
const powerFlash=new THREE.PointLight(0x72eaff,0,18);powerFlash.position.set(0,4,2.5);scene.add(powerFlash);
lightning.visible=false;
const props=new THREE.Group();scene.add(props);
function clearProps(){while(props.children.length){const o=props.children.pop();o.parent=null;}}
function temple(){clearProps();const stone=mat(0xb88759), roof=mat(0x9a4537), flag=mat(0xf5bd45);
 for(let i=-2;i<=2;i++){box(props,.42,4,.42,stone,i*2.3,1.8,-4);box(props,2.2,.35,.7,stone,i*2.3,3.85,-4);}
 box(props,12,.45,1.0,roof,0,4.2,-4);box(props,8,.6,.9,roof,0,4.65,-4);
 for(let i=0;i<9;i++){const f=box(props,.12,.8,.05,flag,-5+i*1.25,5.3,-3.7);f.rotation.z=(i%2?-.18:.18);}
 for(let i=0;i<12;i++){const c=box(props,.18,.18,.18,mat(i%2?0xff7b38:0xffdf74),-5+Math.random()*10,Math.random()*2+.4,-1-Math.random()*3);c.rotation.set(Math.random(),Math.random(),Math.random());}
}
function festival(){clearProps();const stone=mat(0xb88759),roof=mat(0x9a4537),flagColors=[0xf5bd45,0xf26c55,0x48c9a0];
 for(let i=-2;i<=2;i++){box(props,.42,4,.42,stone,i*2.3,1.8,-4);box(props,2.2,.35,.7,stone,i*2.3,3.85,-4);}
 box(props,12,.45,1.0,roof,0,4.2,-4);box(props,8,.6,.9,roof,0,4.65,-4);
 for(let i=0;i<9;i++){const x=-5+i*1.25;box(props,.055,1.1,.05,mat(0xb78b45),x,5.0,-3.65);const shape=new THREE.Shape();shape.moveTo(0,0);shape.lineTo(.75,.25);shape.lineTo(0,.55);shape.closePath();const banner=new THREE.Mesh(new THREE.ShapeGeometry(shape),mat(flagColors[i%3]));banner.position.set(x,4.85,-3.6);props.add(banner);}
 // Small block-shaped festival crowd stays behind the hero so the character remains unobstructed.
 const crowdMats=[mat(0xd96b4b),mat(0x4b91bd),mat(0xe4b94e),mat(0x6c9d68),mat(0xb58ac8)];
 for(let i=0;i<10;i++){const x=-6.1+i*1.35;if(Math.abs(x)<2.3)continue;const shirtM=crowdMats[i%crowdMats.length];box(props,.38,.62,.28,shirtM,x,.45,-2.9);box(props,.32,.32,.3,mat(0x9a603c),x,.94,-2.9);}
 for(let i=0;i<12;i++){const c=box(props,.18,.18,.18,mat(i%2?0xff7b38:0xffdf74),-5+Math.random()*10,Math.random()*2+.4,-1-Math.random()*3);c.rotation.set(Math.random(),Math.random(),Math.random());}
}
function rainScene(){clearProps();const darkStone=mat(0x344258),far=mat(0x253349);
 for(let i=0;i<7;i++){const x=-8+i*2.65;box(props,1.3,1.2+(i%3)*.45,1.0,far,x,.45,-8-(i%2));}
 for(let i=0;i<5;i++){const x=(i-2)*3.5;box(props,.35,2.3,.35,darkStone,x,1.0,-5);box(props,1.2,.8,1.0,mat(0x273d43),x,2.25,-5);}
}
function forest(){clearProps();const trunk=mat(0x4c352c),leaf=mat(0x1d694b);
 for(let i=0;i<13;i++){let x=(i-6)*1.55;box(props,.42,3,.42,trunk,x,1.1,-4-(i%3));const crown=box(props,1.8,2,1.5,leaf,x,3.1,-4-(i%3));crown.rotation.y=i*.6;}
}
festival();
const sky=new THREE.Color(0x172a4b);
const powerEyeMat=new THREE.MeshStandardMaterial({color:0x7ff5ff,emissive:0x00cfff,emissiveIntensity:2.6,roughness:.18});
function setFace(mode){tear.visible=mode==="sad";mouth.scale.y=mode==="happy"?.55:mode==="sad"?1.65:mode==="angry"?.45:1;mouth.scale.x=mode==="angry"?1.25:1;mouth.position.y=mode==="happy"?2.62:mode==="sad"?2.57:2.63;browL.rotation.z=mode==="angry"?.32:mode==="sad"?.18:mode==="happy"?.04:0;browR.rotation.z=mode==="angry"?-.32:mode==="sad"?-.18:mode==="happy"?-.04:0;eyeL.material=mode==="power"?powerEyeMat:white;eyeR.material=eyeL.material;}
let currentScene=-1;
window.renderCartoonFrame=(frame)=>{
 const t=frame/25, sceneId=Math.min(2,Math.floor(t/5)), local=t-sceneId*5;
 // Rebuild environment props only at scene boundaries, not on every captured frame.
 if(sceneId!==currentScene){
   if(sceneId===0){festival();scene.background.set(0x5b8fc1);scene.fog.color.set(0x5b8fc1);rain.visible=false;hammer.visible=false;setFace("happy");key.color.set(0xffd59a);fill.color.set(0xffa23d);}
   if(sceneId===1){rainScene();scene.background.set(0x17283b);scene.fog.color.set(0x17283b);rain.visible=true;lightning.visible=false;hammer.visible=true;setFace("sad");key.color.set(0x9ab8df);fill.color.set(0x315d91);hammer.position.set(1.75,.05,1.2);hammer.rotation.z=-1.25;}
   if(sceneId===2){forest();scene.background.set(0x071d25);scene.fog.color.set(0x071d25);rain.visible=false;hammer.visible=true;hammer.position.set(.9,.0,.5);hammer.rotation.z=-.2;setFace("power");key.color.set(0xffd36a);fill.color.set(0xffb52e);}
   currentScene=sceneId;
 }
 if(sceneId===2){lightning.visible=local>0.45 && (Math.floor(local*5)%5!==0);powerFlash.intensity=lightning.visible?125:0;fill.intensity=local>0.45?95:35;}
 const walk=Math.sin(local*5.2);
 hero.position.y=sceneId===0?Math.abs(walk)*.08:sceneId===2?Math.max(0,Math.sin(local*2.2))*.18:Math.sin(local*1.4)*.025;
 hero.rotation.y=Math.sin(local*.65)*.13+(sceneId===2?local*.14:0);hero.rotation.z=sceneId===1?-.10:0;
 armPivotL.rotation.z=sceneId===0?-.9+Math.sin(local*4)*.12:sceneId===1?.10:sceneId===2?-.85+Math.sin(local*3)*.10:0;
 armPivotR.rotation.z=sceneId===0?.9+Math.sin(local*4)*.12:sceneId===1?-.10:sceneId===2?-.95-Math.sin(local*3)*.10:0;
 legPivotL.rotation.x=sceneId===0?walk*.22:sceneId===2?-.16:0;legPivotR.rotation.x=sceneId===0?-walk*.22:sceneId===2?.16:0;
 cape.rotation.x=-.08+Math.sin(t*3)*.12;cape.rotation.z=Math.sin(t*2.2)*.08;
 const orbit=sceneId===0?0.15:sceneId===1?-.2:.25;
 const push=(sceneId===0?0:sceneId===1?-.3:.45)+local*.14;
 const angle=orbit+local*.12;
 const close=sceneId===1?2.9:sceneId===2?Math.max(3.0,8.8-local*1.0):8.8-local*.25;
 camera.position.set(Math.sin(angle)*close,sceneId===1?3.05:sceneId===2?3.15:4.0,Math.cos(angle)*(sceneId===1?5.0:sceneId===2?6.2:11-push));
 camera.lookAt(0,sceneId===1?2.65:sceneId===2?2.55:1.8,0);
 if(sceneId===1){const a=rainGeo.attributes.position.array;for(let i=0;i<rainCount;i++){const k=i*6;a[k+1]-=.38;a[k+4]-=.38;if(a[k+1]<0){const x=(Math.random()-.5)*19,z=(Math.random()-.5)*12,y=12+Math.random()*2;a[k]=x;a[k+1]=y;a[k+2]=z;a[k+3]=x-.10;a[k+4]=y-.48;a[k+5]=z;}}rainGeo.attributes.position.needsUpdate=true;}
 sparks.visible=sceneId===2; sparks.children.forEach(s=>{const a=t*2+s.userData.phase;s.position.set(Math.cos(a)*s.userData.radius,1.5+Math.sin(a*1.7)*1.7,Math.sin(a)*s.userData.radius);});
 lightning.visible=sceneId===2 && (Math.floor(local*3)%3!==0);
 if(sceneId===2){const lift=Math.max(0,Math.min(1,(local-1.0)/1.5));hammer.position.set(1.05+lift*.12,.05+lift*2.15,.5);hammer.rotation.z=-.2-lift*1.15;armPivotR.rotation.z=-1.05-lift*.35;}
 renderer.render(scene,camera);
};
window.cartoonReady=true;
window.renderCartoonFrame(0);

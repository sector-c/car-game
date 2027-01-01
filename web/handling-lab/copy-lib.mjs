import { mkdir, copyFile } from 'node:fs/promises';
await mkdir('dist/lib',{recursive:true});
for(const name of ['three.module.js','three.core.js'])await copyFile('node_modules/three/build/'+name,'dist/lib/'+name);
await copyFile('node_modules/three/LICENSE','dist/lib/three-LICENSE.txt');
import {readFile,writeFile} from 'node:fs/promises';
for(const [src,name] of [['loaders/GLTFLoader.js','GLTFLoader.js'],['utils/BufferGeometryUtils.js','BufferGeometryUtils.js'],['utils/SkeletonUtils.js','SkeletonUtils.js']]){
  let source=await readFile('node_modules/three/examples/jsm/'+src,'utf8');
  source=source.replaceAll("from 'three'","from './three.module.js'").replaceAll("from '../utils/","from './");
  await writeFile('dist/lib/'+name,source);
}

// Adapter to the user's existing Kinora installation. No model or font bundled.
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import fs from 'node:fs';
const [home, input, out, voice='af_heart']=process.argv.slice(2);
try {
 const {speak,RATE}=await import(pathToFileURL(path.resolve(home,'engine/tts.js')).href);
 const {writeWav}=await import(pathToFileURL(path.resolve(home,'engine/audio.js')).href);
 const text=fs.readFileSync(input,'utf8');
 const r=await speak(text,{voice}); writeWav(out,[r.audio],RATE);
 fs.writeFileSync(out+'.words.json',JSON.stringify(r.words));
} catch(e) {console.error(String(e.message||e).slice(0,1000));process.exit(1)}

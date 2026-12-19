// Runs on Node.js without dependencies. Optional: pass an output PGM path.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const ctx={window:{}};vm.createContext(ctx);vm.runInContext(fs.readFileSync("static/vendor/qr.js","utf8"),ctx);
const uri="zcash:ztestsapling10yy2ex5dcqkclhc7z7yrnjq2z6feyjad56ptwlfgmy77dmaqqrl9gyhprdx59qgmsnyfska2kez?amount=0.025&memo=UkVGLTIwMjYtMDAx&label=Campus%20workshop&message=Workshop%20participation";
const qr=new ctx.window.QRCode(-1,0);qr.addData(uri);qr.make();
const n=qr.getModuleCount(),s=8,w=(n+8)*s,buffer=Buffer.alloc(w*w,255);
assert(n>=21 && n<=177 && (n-21)%4===0);
for(let r=0;r<n;r++)for(let c=0;c<n;c++)if(qr.isDark(r,c))for(let y=0;y<s;y++)buffer.fill(0,((r+4)*s+y)*w+(c+4)*s,((r+4)*s+y)*w+(c+5)*s);
if(process.argv[2])fs.writeFileSync(process.argv[2],Buffer.concat([Buffer.from("P5\n"+w+" "+w+"\n255\n"),buffer]));
console.log("QR encoded successfully: "+n+"×"+n+" modules. URI: "+uri);

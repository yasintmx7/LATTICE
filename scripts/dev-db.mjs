import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { readFile, writeFile, mkdir, access } from "node:fs/promises";
import { resolve, join } from "node:path";
import { createRequire } from "node:module";

// Development/test only. PostgreSQL is local and can be stopped; production uses managed PostgreSQL.
const root = resolve(import.meta.dirname, "..");
const data = join(root, ".local", "postgres");
const require = createRequire(join(root,"tools/dev-db/package.json"));
const { Client } = require("pg");
const native = join(root,"tools/dev-db/node_modules/@embedded-postgres/windows-x64/native");
const bin = join(native,"bin");
const run=(name,args)=>{const r=spawnSync(join(bin,`${name}.exe`),args,{windowsHide:true,stdio:"ignore",timeout:30000});if(r.status!==0)throw new Error(`${name} failed: ${r.stderr||r.stdout}`);return r.stdout;};
const mode=process.argv[2]||"start";
await mkdir(join(root,".local"),{recursive:true});
if(mode==="stop"){run("pg_ctl",["-D",data,"-m","fast","stop"]);console.log("Local PostgreSQL stopped");process.exit(0);}
const envPath=join(root,".env");
let existing="";try{existing=await readFile(envPath,"utf8");}catch{}
if(existing && !existing.includes("# Generated local development configuration"))throw new Error("Existing .env is not owned by this helper; configure PostgreSQL manually");
const adminPassword=existing.match(/LATTICE_DATABASE_ADMIN_URL=postgresql\+asyncpg:\/\/postgres:([^@]+)@/)?.[1]||randomBytes(24).toString("hex");
const runtimePassword=existing.match(/LATTICE_DATABASE_URL=postgresql\+asyncpg:\/\/lattice_runtime:([^@]+)@/)?.[1]||randomBytes(24).toString("hex");
try{await access(join(data,"PG_VERSION"));}catch{const pwfile=join(root,".local","pg-init-password");await writeFile(pwfile,adminPassword,{mode:0o600});run("initdb",["-D",data,"-U","postgres","--auth=scram-sha-256",`--pwfile=${pwfile}`,"--encoding=UTF8","--locale=C"]);await (await import("node:fs/promises")).unlink(pwfile);}
const status=spawnSync(join(bin,"pg_ctl.exe"),["-D",data,"status"],{windowsHide:true,encoding:"utf8"});
if(status.status!==0)run("pg_ctl",["-D",data,"-l",join(root,".local","postgres.log"),"-o","-h 127.0.0.1 -p 55432","-w","start"]);
const client=new Client({host:"127.0.0.1",port:55432,user:"postgres",password:adminPassword,database:"postgres",connectionTimeoutMillis:5000});await client.connect();
for(const name of ["lattice_dev","lattice_test"]){const found=await client.query("SELECT 1 FROM pg_database WHERE datname=$1",[name]);if(!found.rowCount)await client.query(`CREATE DATABASE ${name}`);}
const found=await client.query("SELECT 1 FROM pg_roles WHERE rolname='lattice_runtime'");if(!found.rowCount)await client.query(`CREATE ROLE lattice_runtime LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '${runtimePassword}'`);
await client.end();
if(!existing){await writeFile(envPath,`# Generated local development configuration; never commit.\nLATTICE_ENVIRONMENT=development\nLATTICE_AUTH_MODE=local\nLATTICE_STORAGE_MODE=local\nLATTICE_DATABASE_ADMIN_URL=postgresql+asyncpg://postgres:${adminPassword}@127.0.0.1:55432/lattice_dev\nLATTICE_DATABASE_URL=postgresql+asyncpg://lattice_runtime:${runtimePassword}@127.0.0.1:55432/lattice_dev\nLATTICE_SECRET_KEY=${randomBytes(48).toString("hex")}\nLATTICE_WORKER_TOKEN=${randomBytes(40).toString("hex")}\nLATTICE_ALLOWED_ORIGINS=["http://127.0.0.1:3000","http://localhost:3000"]\nLATTICE_LOCAL_STORAGE=.local/uploads\n`,{mode:0o600});}
console.log("Local PostgreSQL ready on 127.0.0.1:55432; development credentials stored only in ignored .env");

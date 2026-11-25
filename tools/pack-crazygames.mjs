#!/usr/bin/env node
// tools/pack-crazygames.mjs — CrazyGames 提交包(zip 单 index.html,SUBMISSION-crazygames §3)
// 用法: node tools/pack-crazygames.mjs   → release/pov-ride-crazygames-v<VER>.zip
// VER 自动从 index.html 指纹行提取;release/ 不入库(zip 产物,呼应「截图不入库」纪律)
import { execSync } from 'node:child_process';
import { mkdirSync, existsSync } from 'node:fs';

const src = execSync(`grep -m1 '__PRW_FACTORY_VER = ' index.html`).toString();
const ver = (src.match(/= (\d+)/) || [])[1];
if (!ver) { console.error('VER 提取失败'); process.exit(1); }

mkdirSync('release', { recursive: true });
const out = `release/pov-ride-crazygames-v${ver}.zip`;
if (existsSync(out)) execSync(`rm '${out}'`);
execSync(`zip -j -q '${out}' index.html`);
const size = parseInt(execSync(`stat -f%z '${out}'`).toString().trim(), 10);
console.log(`${out}  (${(size / 1024).toFixed(0)} KB)`);

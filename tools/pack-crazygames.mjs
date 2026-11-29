#!/usr/bin/env node
// tools/pack-crazygames.mjs — CrazyGames/itch 提交包(index.html + vendor/,SUBMISSION-crazygames §3)
// 用法: node tools/pack-crazygames.mjs   → release/pov-ride-crazygames-v<VER>.zip
// VER 自动从 index.html 指纹行提取;release/ 不入库(zip 产物,呼应「截图不入库」纪律)
// v615 起 module 主脚本 import 'three'(importmap → ./vendor/three/...)——zip 必须带 vendor/
// v685 起 assets/audio/ 必须带(v444 音频外置化后打包脚本一直漏带——上线全程无声实锤 2026-11-29;加载端有 console.warn 兜底,包内补齐才是正解)
// 目录结构(曾只打 index.html 单文件,itch 上 vendor 404 → 主脚本不执行 → boot 卡 88% 实锤)
import { execSync } from 'node:child_process';
import { mkdirSync, existsSync } from 'node:fs';

const src = execSync(`grep -o '__PRW_FACTORY_VER = [0-9]*' index.html`).toString();   // -o 只取匹配片段——整行是 MB 级版本链,grep -m1 全行输出曾爆 execSync maxBuffer(ENOBUFS 实锤 v699 打包)
const ver = (src.match(/= (\d+)/) || [])[1];
if (!ver) { console.error('VER 提取失败'); process.exit(1); }

mkdirSync('release', { recursive: true });
const out = `release/pov-ride-crazygames-v${ver}.zip`;
if (existsSync(out)) execSync(`rm '${out}'`);
execSync(`zip -q '${out}' index.html`);            // 根:不带 -j,保住后续条目相对路径
execSync(`zip -rq '${out}' vendor assets -x '*.DS_Store'`); // vendor/three + assets/audio 相对路径原样
const size = parseInt(execSync(`stat -f%z '${out}'`).toString().trim(), 10);
console.log(`${out}  (${(size / 1024).toFixed(0)} KB)`);

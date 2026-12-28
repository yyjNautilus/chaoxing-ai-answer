// 校验内嵌字体表完整性：把脚本里的 FONT_TABLE_JSON 表达式求值后 JSON.parse
const fs = require('fs');
const path = require('path');

const FILE = path.join(__dirname, '..', '学习通答题-精简版.user.js');
const src = fs.readFileSync(FILE, 'utf-8');

const start = src.indexOf('const FONT_TABLE_JSON =');
const end = src.indexOf('function loadFontTable()', start);
if (start < 0 || end < 0) { console.log('FAIL: 找不到内嵌字体表'); process.exit(1); }

const expr = src.slice(start + 'const FONT_TABLE_JSON ='.length, src.lastIndexOf(';', end)) + '';
const value = new Function('return (' + expr.replace(/\n/g, '') + ');')();
const table = JSON.parse(value);

console.log('内嵌条目数:', Object.keys(table).length);
console.log('抽样:', Object.entries(table).slice(0, 2));
console.log('对照表 byte 长度:', Buffer.byteLength(value, 'utf-8'));
process.exit(Object.keys(table).length === 20906 ? 0 : 1);

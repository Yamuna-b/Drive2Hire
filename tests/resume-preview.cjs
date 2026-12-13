const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const context=vm.createContext({});vm.runInContext(fs.readFileSync('extension/side_panel/resume-preview.js','utf8'),context);
const html=context.Drive2HireResumePreview.html({filename:'Resume <test>.docx',content:'Student <script>alert(1)</script>\nEducation\nB.E.\nSkills\nPython & SQL\nProjects\nAn API'});
assert(!html.includes('<script>'));assert(html.includes('&lt;script&gt;'));assert(html.includes('Python &amp; SQL'));assert(html.includes('<h2>Education</h2>'));assert(html.includes('@page{size:A4'));assert(!html.includes('src="http'));assert(!html.includes('<form'));
console.log('Printable preview escapes uploaded text and uses local print styles without scripts or remote resources');

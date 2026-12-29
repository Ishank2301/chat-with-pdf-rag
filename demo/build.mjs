import {copyFile, mkdir} from 'node:fs/promises';
await mkdir('dist',{recursive:true});
for (const file of ['app.mjs','index.html','style.css','search.mjs']) {
  await copyFile(file, 'dist/' + file);
}
for (const file of ['pdf.min.mjs','pdf.worker.min.mjs']) {
  await copyFile('node_modules/pdfjs-dist/build/' + file, 'dist/' + file);
}
await copyFile('node_modules/pdfjs-dist/LICENSE','dist/PDFJS-LICENSE.txt');

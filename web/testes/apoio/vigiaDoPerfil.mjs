// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Espera o teste acabar, de qualquer jeito (fim normal, erro ou processo morto pelo timeout), fecha o Edge dele e apaga o perfil dele, e só esse.
// Quem o chama é navegador.mjs: node vigiaDoPerfil.mjs <pid do teste> <pid do Edge> <pasta do perfil>
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { execFileSync, spawn } from 'node:child_process';
const [teste, edge, perfil] = [Number(process.argv[2]), Number(process.argv[3]), path.resolve(process.argv[4])];
if (path.dirname(perfil) !== path.resolve(os.tmpdir()) || !/^mc-tecla-\w{6}$/.test(path.basename(perfil))) process.exit(2);
// O timeout do Git Bash mata os filhos do teste. Quem fica de vigia é um neto, solto: o filho o lança e sai.
if (process.argv[5] !== 'fica') { spawn(process.execPath, [...process.argv.slice(1, 5), 'fica'], { detached: true, windowsHide: true, stdio: 'ignore' }).unref(); process.exit(0); }
const vivo = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
const dorme = (ms) => new Promise((r) => setTimeout(r, ms));
while (vivo(teste)) await dorme(500);
if (fs.existsSync(perfil) && vivo(edge)) try { execFileSync('taskkill', ['/PID', String(edge), '/T', '/F'], { windowsHide: true, stdio: 'ignore' }); } catch {}
for (let i = 0; i < 40 && fs.existsSync(perfil); i++) { try { fs.rmSync(perfil, { recursive: true, force: true }); } catch {} await dorme(500); }

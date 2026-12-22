'use strict';
// Mutex local: o SO libera a porta quando o processo termina, inclusive após falhas.
// Não grava PID nem remove arquivos do perfil. Colisão de porta falha de forma segura.
const net = require('node:net');
const fs = require('node:fs');
const crypto = require('node:crypto');
function portaPerfil(dir) {
    const real = fs.realpathSync(dir);
    const canon = process.platform === 'win32' ? real.toLowerCase() : real;
    return 20000 + crypto.createHash('sha256').update(canon).digest().readUInt32BE(0) % 20000;
}
async function adquirir(dir) {
    const porta = portaPerfil(dir);
    const server = net.createServer(socket => socket.destroy());
    await new Promise((resolve, reject) => {
        server.once('error', reject);
        server.listen({host:'127.0.0.1', port:porta, exclusive:true}, resolve);
    });
    return () => new Promise(resolve => server.close(resolve));
}
module.exports = {adquirir, portaPerfil};

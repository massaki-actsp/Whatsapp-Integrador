'use strict';
// Entrada compatível: por padrão, o diagnóstico não lê nem envia a fila.
process.argv.push('--diagnostico');
require('./ponte/index.js');

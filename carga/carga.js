/* Teste de carga (k6) com taxa de chegada controlada, igual para todos os cenários.

 Variáveis (-e NOME=valor):
   APP      memory-bound | cpu-bound | io-bound (escolhe as requisições em PRESETS)
   URL      endereço da aplicação, ex.: http://150.165.85.77:8211
   RPS      taxa (req/s) que satura 1 pod, medida na calibração
   MODO     teste (padrão) | calibracao
   CAL_MAX  taxa máxima da calibração (padrão 200)
   CONEXAO  reuso (padrão) | nova. "nova" abre uma conexão TCP por requisição. O Service
            do Kubernetes escolhe o pod por conexão; com conexões reaproveitadas, as que
            foram abertas antes de o HPA criar réplicas continuam presas ao primeiro pod.
   PICO     fração do RPS na fase alta (padrão 1.3; use 1.5 para ficar bem acima do joelho)

 MODO=teste: fases baixa (30% de RPS), média (70%), alta (130%) e volta à baixa
 (para observar o scale-down). Total: 19 min.
 MODO=calibracao: degraus de 1 min de CAL_MAX/10 até CAL_MAX, com 1 pod e sem HPA/VPA.

 Exemplo (na raiz do repositório):
   k6 run -e APP=memory-bound -e URL=http://150.165.85.77:8211 -e RPS=60 \
     --out csv=resultados/memory-bound-hpa-a.k6.csv carga/carga.js
 */

import http from 'k6/http';
import { check } from 'k6';

const IMG = __ENV.APP === 'cpu-bound'
  ? open('./lena-borrada-128.jpg', 'b')
  : null;

const PRESETS = {
  'memory-bound': [
    // Mistura de buscas pesadas (OR, termos frequentes), médias e leves sobre o
    // corpus carregado pelo postStart (20 mil docs, seed 42).
    { method: 'GET', path: '/search?q=baba%20beba&mode=or&limit=10' },
    { method: 'GET', path: '/search?q=biba%20boba&mode=or&limit=10' },
    { method: 'GET', path: '/search?q=buba%20baba&mode=or&limit=10' },
    { method: 'GET', path: '/search?q=baba%20daci&mode=and&limit=10' },
    { method: 'GET', path: '/search?q=beba%20deci&mode=and&limit=10' },
    { method: 'GET', path: '/search?q=boba%20doci&mode=and&limit=10' },
    { method: 'GET', path: '/search?q=dacica&mode=and&limit=10' },
    { method: 'GET', path: '/search?q=decica&mode=and&limit=10' },
    { method: 'GET', path: '/search?q=ducica&mode=and&limit=10' },
  ],
  'cpu-bound': [
    // Restauração de imagem pelo algoritmo Richardson-Lucy.
    {
      method: 'POST',
      path: '/restore',
      body: IMG,
      headers: { 'Content-Type': 'image/jpeg' },
    },
  ],
  'io-bound': [
    // Mistura de leitura (com e sem cache) e escrita com fsync.
    // Pesos pela repetição: 4 leituras sem cache, 2 com cache, 3 escritas.
    { method: 'GET', path: '/sum?files=2&nocache=true' },
    { method: 'GET', path: '/sum?files=2&nocache=true' },
    { method: 'GET', path: '/sum?files=3&nocache=true' },
    { method: 'GET', path: '/sum?files=3&nocache=true' },
    { method: 'GET', path: '/sum?files=3' },
    { method: 'GET', path: '/sum?files=5' },
    { method: 'POST', path: '/write?size_kb=1024' },
    { method: 'POST', path: '/write?size_kb=1024' },
    { method: 'POST', path: '/write?size_kb=2048' },
  ],
};

const APP = __ENV.APP || 'memory-bound';
const URL = __ENV.URL;
const RPS = Number(__ENV.RPS || 50);
const MODO = __ENV.MODO || 'teste';
const CAL_MAX = Number(__ENV.CAL_MAX || 200);
const CONEXAO = __ENV.CONEXAO || 'reuso';
const PICO = Number(__ENV.PICO || 1.3);
const REQS = PRESETS[APP];

if (!URL || !REQS) {
  throw new Error('Defina -e URL=... e -e APP=memory-bound|cpu-bound|io-bound');
}

// Fases do teste: [duração, fração de RPS]. Rampas de 1 min entre os patamares.
const FASES = [
  ['1m', 0.3], ['3m', 0.3],   // baixa
  ['1m', 0.7], ['3m', 0.7],   // média
  ['1m', PICO], ['4m', PICO], // alta (acima da capacidade de 1 pod)
  ['1m', 0.3], ['5m', 0.3],   // volta à baixa
];

function estagios() {
  if (MODO === 'calibracao') {
    const passos = [];
    for (let i = 1; i <= 10; i++) {
      const alvo = Math.round((CAL_MAX * i) / 10);
      passos.push({ duration: '10s', target: alvo }, { duration: '50s', target: alvo });
    }
    return passos;
  }
  return FASES.map(([duration, f]) => ({ duration, target: Math.max(1, Math.round(RPS * f)) }));
}

export const options = {
  scenarios: {
    carga: {
      executor: 'ramping-arrival-rate',
      startRate: MODO === 'calibracao' ? 1 : Math.max(1, Math.round(RPS * 0.3)),
      timeUnit: '1s',
      preAllocatedVUs: 50,
      maxVUs: 1000,
      stages: estagios(),
    },
  },
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
  discardResponseBodies: true,
  noConnectionReuse: CONEXAO === 'nova',
};

export default function () {
  const r = REQS[Math.floor(Math.random() * REQS.length)];
  const params = { timeout: '10s', headers: r.headers || {}, tags: { name: r.path.split('?')[0] } };
  const res = http.request(r.method, URL + r.path, r.body || null, params);
  check(res, { 'status 2xx': (x) => x.status >= 200 && x.status < 300 });
}

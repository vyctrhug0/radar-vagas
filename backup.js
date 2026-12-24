'use strict';

// Parte protegida do backup: currículo-base, currículos e mensagens. Tem nome e contatos,
// então só sai do aparelho cifrada com a senha escolhida (PBKDF2 + AES-GCM).
const Backup = (() => {
  const ITERACOES = 310000;
  const MIN_SENHA = 8;

  const paraBase64 = bytes => { let s = ''; for (const b of bytes) s += String.fromCharCode(b); return btoa(s); };
  const deBase64 = t => Uint8Array.from(atob(t), c => c.charCodeAt(0));

  async function derivar(senha, sal) {
    const material = await crypto.subtle.importKey('raw', new TextEncoder().encode(senha), 'PBKDF2', false, ['deriveKey']);
    return crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt: sal, iterations: ITERACOES },
      material, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
  }

  async function cifrar(dados, senha) {
    const sal = crypto.getRandomValues(new Uint8Array(16));
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const cifrado = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, await derivar(senha, sal),
      new TextEncoder().encode(JSON.stringify(dados)));
    return { sal: paraBase64(sal), iv: paraBase64(iv), dados: paraBase64(new Uint8Array(cifrado)) };
  }

  // Lança erro se a senha estiver errada ou o arquivo tiver sido alterado.
  async function decifrar(pacote, senha) {
    const claro = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: deBase64(pacote.iv) },
      await derivar(senha, deBase64(pacote.sal)), deBase64(pacote.dados));
    return JSON.parse(new TextDecoder().decode(claro));
  }

  return { MIN_SENHA, cifrar, decifrar };
})();

if (typeof module !== 'undefined') module.exports = Backup;

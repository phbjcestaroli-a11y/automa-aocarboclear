const {test} = require('node:test');
const assert = require('node:assert/strict');
const authorize = require('./authorize.cjs');

function check(password, origin) {
  const headers = {host:'app.example.org',origin,
    authorization:'Basic '+Buffer.from('admin:'+password).toString('base64')};
  const res = {writeHead(status){this.status=status},end(){},setHeader(){}};
  return authorize({headers},res) ? 200 : res.status;
}

test('bloqueia acesso sem configuração',()=>{
  delete process.env.APP_PASSWORD;
  assert.equal(check(''),503);
});
test('rejeita senha inválida e origem externa',()=>{
  process.env.APP_PASSWORD='local-test';
  assert.equal(check('errada'),401);
  assert.equal(check('local-test','https://externo.example.org'),403);
});
test('aceita o operador na mesma origem',()=>{
  process.env.APP_PASSWORD='local-test';
  assert.equal(check('local-test','https://app.example.org'),200);
});

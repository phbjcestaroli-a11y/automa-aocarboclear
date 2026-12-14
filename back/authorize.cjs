const {timingSafeEqual,createHash} = require('node:crypto');

function digest(value) {
  return createHash('sha256').update(value).digest();
}

// Same-origin browser requests only, including SSE and downloads.
module.exports = function authorize(req, res) {
  const secret = process.env.APP_PASSWORD;
  const reject = (status) => {
    res.writeHead(status, {'Cache-Control':'no-store', ...(status === 401
      ? {'WWW-Authenticate':'Basic realm="Painel", charset="UTF-8"'} : {})});
    res.end();
    return false;
  };
  if (!secret) return reject(503);
  if (req.headers['sec-fetch-site'] === 'cross-site') return reject(403);
  if (req.headers.origin) {
    try {
      if (new URL(req.headers.origin).host !== req.headers.host) return reject(403);
    } catch { return reject(403); }
  }
  const expected = 'Basic ' + Buffer.from('admin:' + secret).toString('base64');
  if (!timingSafeEqual(digest(expected), digest(req.headers.authorization || ''))) return reject(401);
  res.setHeader('Cache-Control', 'no-store');
  return true;
};

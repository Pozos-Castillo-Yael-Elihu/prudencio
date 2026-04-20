/*
  TFJS Loader
  Carga TensorFlow.js y modelos comunes (coco-ssd) desde CDN, expone una API simple.
  Uso en HTML:
    <script src="/static/tfjs/loader.js"></script>
    <script>
      await TFJSLoader.ensure();
      const model = await TFJSLoader.loadCocoSsd();
      const preds = await model.detect(imgEl);
      console.log(preds);
    </script>
*/
(function(global){
  const CDN_TFJS = "https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.20.0/dist/tf.min.js";
  const CDN_COCO = "https://cdn.jsdelivr.net/npm/@tensorflow-models/coco-ssd@2.2.2";

  async function loadScript(src){
    return new Promise((resolve, reject)=>{
      const s = document.createElement('script');
      s.src = src; s.async = true; s.onload = resolve; s.onerror = reject;
      document.head.appendChild(s);
    });
  }

  async function ensureTF(){
    if(global.tf) return;
    await loadScript(CDN_TFJS);
  }

  async function loadCocoSsd(){
    await ensureTF();
    if(global.cocoSsd) return global.cocoSsd.load();
    await loadScript(CDN_COCO + "/dist/coco-ssd.min.js");
    return global.cocoSsd.load();
  }

  global.TFJSLoader = {
    ensure: ensureTF,
    loadCocoSsd
  };
})(window);

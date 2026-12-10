/* "এই দাম আপনার সাইটে বসান": ব্লগ/সাইটে বসানোর কোড দেখায় (ছোট iframe উইজেট + সাধারণ লিংক) */
(function(){var b=document.querySelector(".emb");if(!b)return;b.addEventListener("click",function(){
var o=location.origin,c=b.dataset.c,i=b.dataset.i,n=b.dataset.n,box=document.getElementById("embbox");
if(box){box.hidden=!box.hidden;return}
var esc=function(x){return x.replace(/&/g,"&amp;").replace(/"/g,"&quot;").replace(/</g,"&lt;")};
var code='<iframe src="'+o+'/embed/?c='+encodeURIComponent(c)+'&id='+encodeURIComponent(i)+'" width="100%" height="190" style="border:0;max-width:440px" loading="lazy" title="'+esc(n)+' দাম"></iframe>\n<p style="font-size:13px;margin:4px 0">সব দোকানের দাম: <a href="'+o+'/p/'+i+'/">'+esc(n)+' দাম বাংলাদেশে · দামতুলনা</a></p>';
box=document.createElement("div");box.id="embbox";box.className="embbox";
box.innerHTML='<p>নিচের কোড কপি করে আপনার ব্লগ বা সাইটে বসান। দাম প্রতিদিন নিজে থেকে হালনাগাদ হবে।</p><textarea readonly rows="5"></textarea><button type="button">কোড কপি করুন</button>';
box.querySelector("textarea").value=code;b.parentNode.after(box);
box.querySelector("button").addEventListener("click",function(){var ta=box.querySelector("textarea");ta.select();
try{navigator.clipboard.writeText(ta.value)}catch(e){document.execCommand("copy")}this.textContent="কপি হয়েছে ✓"});
try{gtag("event","embed_open",{item_id:i})}catch(e){}});})();

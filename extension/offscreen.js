const ext=globalThis.browser??globalThis.chrome;
ext.runtime.onMessage.addListener(m=>{if(m?.target==='offscreen'&&m.kind==='beep')tasktimeBeep(m.volume)});

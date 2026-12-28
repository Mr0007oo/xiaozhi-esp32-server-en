#!/usr/bin/env python3
"""Generate the pinned Deepgram Flux TTS catalogue from the official voice page."""
import urllib.request
from collections import OrderedDict
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://developers.deepgram.com/docs/flux-tts/voices'
CODES = {
'English':'en-us','Dutch':'nl','Dutch (Flemish)':'nl-be','French':'fr','German':'de','German (Swiss)':'de-ch','Hindi':'hi','Italian':'it','Japanese':'ja','Portuguese (Brazil)':'pt-br','Portuguese (Portugal)':'pt-pt','Russian':'ru','Spanish':'es','Bengali':'bn','Bulgarian':'bg','Catalan':'ca','Chinese (Mandarin)':'zh','Chinese (Taiwanese Mandarin)':'zh-tw','Chinese (Cantonese)':'yue','Croatian':'hr','Czech':'cs','Danish':'da','Estonian':'et','Finnish':'fi','Greek':'el','Gujarati':'gu','Hungarian':'hu','Indonesian':'id','Kannada':'kn','Korean':'ko','Latvian':'lv','Lithuanian':'lt','Malay':'ms','Marathi':'mr','Norwegian':'no','Polish':'pl','Romanian':'ro','Slovak':'sk','Slovenian':'sl','Swedish':'sv','Tagalog':'tl','Tamil':'ta','Telugu':'te','Turkish':'tr','Ukrainian':'uk','Urdu':'ur','Vietnamese':'vi'}
HINTS = {'en-us':'en','nl':'nl','nl-be':'nl-BE','fr':'fr','de':'de','de-ch':'de','hi':'hi','it':'it','ja':'ja','pt-br':'pt-BR','pt-pt':'pt-PT','ru':'ru','es':'es','bn':'bn','bg':'bg','ca':'ca','zh':'zh-CN','zh-tw':'zh-TW','yue':'zh-HK','hr':'hr','cs':'cs','da':'da','et':'et','fi':'fi','el':'el','gu':'gu','hu':'hu','id':'id','kn':'kn','ko':'ko','lv':'lv','lt':'lt','ms':'ms','mr':'mr','no':'no','pl':'pl','ro':'ro','sk':'sk','sl':'sl','sv':'sv','tl':'tl','ta':'ta','te':'te','tr':'tr','uk':'uk','ur':None,'vi':'vi'}
# Override only where the first official female entry has a non-local accent, and preserve known defaults.
PRIMARY = {'en-us':{'male':'flux-jordan-en','female':'flux-sienna-en'},'fr':{'male':'flux-arnaud-fr','female':'flux-camille-fr'},'hi':{'male':'flux-ajay-hi','female':'flux-anjali-hi'}}
OPTIONAL_PRIORITY = {'hi': ['flux-shreya-hi']}
OLD_IDS = {'flux-ajay-hi':'TTS_DeepgramFlux_0001','flux-anjali-hi':'TTS_DeepgramFlux_0002','flux-shreya-hi':'TTS_DeepgramFlux_0003','flux-sienna-en':'TTS_DeepgramFlux_0004','flux-jordan-en':'TTS_DeepgramFlux_0005','flux-jess-en':'TTS_DeepgramFlux_0006','flux-heather-en':'TTS_DeepgramFlux_0007','flux-cole-en':'TTS_DeepgramFlux_0008','flux-hannah-en':'TTS_DeepgramFlux_0009','flux-cliff-en':'TTS_DeepgramFlux_0010'}
class Parser(HTMLParser):
 def __init__(self):
  super().__init__(); self.heading=''; self.h=False; self.table=False; self.row=False; self.cell=False; self.cells=[]; self.buf=''; self.groups=OrderedDict()
 def handle_starttag(self,t,a):
  if t in ('h1','h2','h3','h4'): self.h=True; self.buf=''
  if t=='table': self.table=True
  if self.table and t=='tr': self.row=True; self.cells=[]
  if self.row and t in ('td','th'): self.cell=True; self.buf=''
 def handle_data(self,d):
  if self.h or self.cell: self.buf += d+' '
 def handle_endtag(self,t):
  if t in ('h1','h2','h3','h4') and self.h: self.heading=' '.join(self.buf.split()); self.h=False
  if t in ('td','th') and self.cell: self.cells.append(' '.join(self.buf.split())); self.cell=False
  if t=='tr' and self.row:
   if len(self.cells)>=4 and self.cells[0].lower()!='voice': self.groups.setdefault(self.heading,[]).append(self.cells[:4])
   self.row=False
  if t=='table': self.table=False

def q(s): return "'"+s.replace("'","''")+"'"
def main():
 req=urllib.request.Request(URL,headers={'User-Agent':'Mozilla/5.0'})
 p=Parser(); p.feed(urllib.request.urlopen(req,timeout=30).read().decode('utf8','ignore'))
 raw=OrderedDict()
 for heading, rows in p.groups.items():
  if heading in ('Featured voices','More voices'): label,status='English','standard'
  else: status='early_access' if 'Early Access' in heading else 'standard'; label=heading.replace(' — Early Access','')
  if label not in CODES: continue
  code=CODES[label]; data=raw.setdefault(code,{'name':label,'availability':status,'voices':[]})
  for name,model,accent,gender in rows:
   if model.startswith('flux-') and gender.lower() in ('male','female') and not any(v['model']==model for v in data['voices']):
    data['voices'].append({'name':name,'model':model,'accent':accent,'gender':gender.lower()})
 if len(raw)!=47 or sum(len(x['voices']) for x in raw.values())!=356: raise SystemExit(f'Catalogue mismatch: {len(raw)} languages, {sum(len(x["voices"]) for x in raw.values())} voices')
 for code,data in raw.items():
  primary=PRIMARY.get(code,{})
  for gender in ('male','female'):
   model=primary.get(gender) or next((v['model'] for v in data['voices'] if v['gender']==gender),None)
   if model and not any(v['model']==model and v['gender']==gender for v in data['voices']): raise SystemExit(f'Bad primary {model}')
   primary[gender]=model
  ordered=[]
  for model in (primary['male'],primary['female']):
   v=next((v for v in data['voices'] if v['model']==model),None)
   if v and v not in ordered: ordered.append(v)
  for model in OPTIONAL_PRIORITY.get(code, []):
   v=next((v for v in data['voices'] if v['model']==model),None)
   if v and v not in ordered: ordered.append(v)
  ordered += [v for v in data['voices'] if v not in ordered]
  for v in ordered: v['priority']='male' if v['model']==primary['male'] else 'female' if v['model']==primary['female'] else 'optional'
  data['voices']=ordered; data['primary']=primary; data['stt_hint']=HINTS[code]
  data['default_voice']='flux-sienna-en' if code=='en-us' else 'flux-ajay-hi' if code=='hi' else primary['male'] or primary['female']
 lines=["\"\"\"Generated from Deepgram's official Flux TTS voice catalogue.\"\"\"",'',f'SOURCE_URL = {URL!r}',"CATALOGUE_DATE = '2026-12-28'",'','DEEPGRAM_FLUX_LANGUAGES = {']
 for code,d in raw.items():
  lines += [f'    {code!r}: {{',f"        'name': {d['name']!r},",f"        'availability': {d['availability']!r},",f"        'stt_hint': {d['stt_hint']!r},",f"        'primary': {{'male': {d['primary']['male']!r}, 'female': {d['primary']['female']!r}}},",f"        'default_voice': {d['default_voice']!r},","        'voices': ("]
  for v in d['voices']: lines.append('            (%r, %r, %r, %r, %r),'%(v['name'],v['model'],v['accent'],v['gender'],v['priority']))
  lines += ['        ),','    },']
 lines += ['}','',"DEEPGRAM_LANGUAGE_ALIASES = {", "    'english':'en-us','american english':'en-us','us english':'en-us','british english':'en-gb',", "    'dutch':'nl','flemish':'nl-be','dutch (flemish)':'nl-be','belgian dutch':'nl-be','french':'fr','german':'de','swiss german':'de-ch',", "    'hindi':'hi','italian':'it','japanese':'ja','portuguese':'pt-br','brazilian portuguese':'pt-br','portuguese (brazil)':'pt-br','european portuguese':'pt-pt','portuguese (portugal)':'pt-pt',", "    'russian':'ru','spanish':'es','bengali':'bn','bulgarian':'bg','catalan':'ca','chinese':'zh','mandarin':'zh','chinese (mandarin)':'zh','taiwanese mandarin':'zh-tw','chinese (taiwanese mandarin)':'zh-tw','cantonese':'yue','chinese (cantonese)':'yue',", "    'croatian':'hr','czech':'cs','danish':'da','estonian':'et','finnish':'fi','greek':'el','gujarati':'gu','hungarian':'hu','indonesian':'id','kannada':'kn','korean':'ko','latvian':'lv','lithuanian':'lt','malay':'ms','marathi':'mr','norwegian':'no','polish':'pl','romanian':'ro','slovak':'sk','slovenian':'sl','swedish':'sv','tagalog':'tl','filipino':'tl','tamil':'ta','telugu':'te','turkish':'tr','ukrainian':'uk','urdu':'ur','vietnamese':'vi',", "    'zh-cn':'zh','zh-tw':'zh-tw','zh-hk':'yue','nl-be':'nl-be','de-ch':'de-ch','pt-br':'pt-br','pt-pt':'pt-pt','en':'en-us','yue':'yue',", "}","", "DEEPGRAM_FLUX_VOICES = {code: tuple(v[1] for v in data['voices']) for code, data in DEEPGRAM_FLUX_LANGUAGES.items()}", "DEEPGRAM_VOICE_LANGUAGE_CODES = {voice: code for code, voices in DEEPGRAM_FLUX_VOICES.items() for voice in voices}", "DEEPGRAM_VOICE_ALIASES = {}", "for _code, _data in DEEPGRAM_FLUX_LANGUAGES.items():", "    for _name, _model, _accent, _gender, _priority in _data['voices']:", "        DEEPGRAM_VOICE_ALIASES.setdefault(_name.lower(), _model)", "DEEPGRAM_DEFAULT_VOICES = {code: data['default_voice'] for code, data in DEEPGRAM_FLUX_LANGUAGES.items()}", "DEEPGRAM_STT_LANGUAGE_HINTS = {code: data['stt_hint'] for code, data in DEEPGRAM_FLUX_LANGUAGES.items()}",""]
 (ROOT/'main/xiaozhi-server/core/utils/deepgram_flux_catalogue.py').write_text('\n'.join(lines),encoding='utf8')
 rows=[]; next_id=11
 all_voices=[(c,d,v) for c,d in raw.items() for v in d['voices']]
 values=[]
 for sort,(code,d,v) in enumerate(all_voices,1):
  model=v['model']; rid=OLD_IDS.get(model)
  if not rid: rid=f'TTS_DeepgramFlux_{next_id:04d}'; next_id+=1
  state='Early Access' if d['availability']=='early_access' else 'Standard'
  rank=f"Primary {v['priority']}" if v['priority'] in ('male','female') else 'Optional'
  remark=f"{rank} · {v['gender']} · {v['accent']} · {state}"
  values.append("    (%s,'TTS_DeepgramFlux',%s,%s,%s,NULL,%s,%d,1,NOW(),1,NOW())"%(q(rid),q(f"{v['name']} ({d['name']})"),q(model),q(d['name']),q(remark),sort))
 sql="""-- Full Deepgram Flux TTS catalogue from the official voice list.
 -- Preserve the original ten IDs; stable IDs are assigned to every additional voice.
 -- Groq/Kokoro defaults and the Deepgram provider default remain unchanged.
 INSERT INTO ai_tts_voice
     (id, tts_model_id, name, tts_voice, languages, voice_demo, remark, sort,
      creator, create_date, updater, update_date)
 VALUES
 """+",\n".join(values)+"\nON DUPLICATE KEY UPDATE\n    tts_model_id=VALUES(tts_model_id), name=VALUES(name), tts_voice=VALUES(tts_voice),\n    languages=VALUES(languages), remark=VALUES(remark), sort=VALUES(sort), updater=VALUES(updater), update_date=NOW();\n\nUPDATE ai_model_config SET remark='Deepgram Flux TTS: 47 languages, 356 voices. Primary male/female choices are ordered first per language; remaining voices are optional. 34 languages are marked Early Access. Urdu TTS is listed; Flux STT v1.5 does not list Urdu.' WHERE id='TTS_DeepgramFlux';\n"
 (ROOT/'main/manager-api/src/main/resources/db/changelog/202612281000.sql').write_text(sql,encoding='utf8')
 summary=[]
 for code,d in raw.items(): summary.append(f"- {d['name']} ({d['availability']}): male={d['primary']['male'] or '—'}, female={d['primary']['female'] or '—'}, {len(d['voices'])} voices")
 docs="""# Deepgram Flux STT and TTS

 This integration adds separate Flux ASR and TTS providers. Groq ASR and Kokoro/custom TTS remain available and keep their existing defaults.

 ## Endpoints

 - Flux streaming ASR: `wss://api.deepgram.com/v2/listen`, model `flux-general-multi-v1.5`.
 - Flux streaming TTS: `wss://api.deepgram.com/v2/speak`, with voice-specific model IDs.
 - Audio: mono 16 kHz linear16 PCM; TTS PCM is wrapped as WAV for the existing audio pipeline.

 ## Complete voice catalogue

 The official Flux TTS catalogue contains **47 languages and 356 voices**: 13 standard language/locale entries (including English) and 34 Early Access entries. The first available male and female voices are marked primary and sorted first; all remaining voices are optional. Where Deepgram lists only one gender, only the listed voice(s) are shown.

 """+"\n".join(summary)+"""

 Hindi keeps Ajay as its default male voice and Anjali as the primary female voice; Shreya remains an optional choice. American English keeps Sienna as its default and Jordan as the primary male choice. All optional voices can be selected by name or exact model ID.

 **STT caveat:** Urdu appears in the TTS catalogue but is not in Deepgram's current Flux STT v1.5 language table. Urdu voice output can be selected; the server deliberately does not send an unsupported Urdu STT hint.

 ## Language switching

 Flux ASR stays connected for the device session. Automatic mode leaves `language_hints` empty. Manual language changes send a live `Configure` message with the documented language hint and wait for `ConfigureSuccess`; returning to automatic mode clears the hints. Per-device language and voice preferences remain persistent. English regional-accent voices are interchangeable within the English language family.

 ## Credentials

 Do not store the API key in `ai_model_config`. Use a read-only mounted secret at `/run/secrets/deepgram-api-key` or the `DEEPGRAM_API_KEY` environment variable.

 ## Official references

 - [Flux STT multilingual language prompting](https://developers.deepgram.com/docs/flux/language-prompting)
 - [Flux STT configuration](https://developers.deepgram.com/docs/flux/configure)
 - [Flux STT quickstart](https://developers.deepgram.com/docs/flux/quickstart)
 - [Flux TTS quickstart](https://developers.deepgram.com/docs/flux-tts/quickstart)
 - [Flux TTS client messages](https://developers.deepgram.com/docs/flux-tts/client-messages)
 - [Flux TTS voices and languages](https://developers.deepgram.com/docs/flux-tts/voices)
 """
 (ROOT/'main/xiaozhi-server/docs/providers/deepgram-flux.md').write_text(docs,encoding='utf8')
 print(f'Generated {len(raw)} languages and {len(all_voices)} voices; {len(values)} database rows.')

if __name__=='__main__': main()

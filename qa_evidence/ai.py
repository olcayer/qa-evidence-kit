"""Opt-in AI advice using aggregate counts only; no raw test evidence leaves the host."""
import json
import os
import urllib.request

def advise(summary):
    key=os.environ.get('OPENAI_API_KEY')
    model=os.environ.get('OPENAI_MODEL')
    if not key or not model:
        raise ValueError('Set OPENAI_API_KEY and OPENAI_MODEL to enable AI')
    counts={k:summary[k] for k in ('total','statuses','categories')}
    body={'model':model,'messages':[{'role':'system','content':'Suggest up to five QA investigation steps based only on aggregate counts. Do not infer root causes or claim bugs are confirmed.'},{'role':'user','content':json.dumps(counts)}], 'max_completion_tokens':500}
    request=urllib.request.Request('https://api.openai.com/v1/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=30) as response:
        data=json.loads(response.read(1_000_000))
    content=data['choices'][0]['message']['content']
    if not isinstance(content,str): raise ValueError('Unexpected AI response')
    return content[:4000]

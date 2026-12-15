from pathlib import Path
from functools import lru_cache
import json
ROOT=Path(__file__).resolve().parents[1]

@lru_cache(maxsize=1)
def load_model():
    import joblib
    model = joblib.load(ROOT/'ml'/'risk_model.joblib')
    model.n_jobs = 1  # One worker on the free hosting instance.
    return model

def predict_many(records):
    """One vectorized inference for the entire authorized student group."""
    records = list(records)
    results = [{'label':'Awaiting data','tone':'neutral','score':None} for _ in records]
    positions, features = [], []
    for i,record in enumerate(records):
        if record is None or record.attendance is None or record.internal is None or record.assignment is None:
            continue
        positions.append(i)
        features.append([round(record.attendance,1),float(record.internal),float(record.assignment)])
    if not positions:
        return results
    try:
        import pandas as pd
        from ml.train import FEATURES
        model = load_model()
        frame = pd.DataFrame(features, columns=FEATURES)
        probabilities = model.predict_proba(frame)
        for i,probs in zip(positions,probabilities):
            best = int(probs.argmax())
            label = str(model.classes_[best])
            results[i] = {'label':label,'tone':{'At Risk':'danger','Needs Attention':'warning','Not at Risk':'success'}.get(label,'neutral'),'score':round(float(probs[best])*100,1)}
    except (FileNotFoundError,ImportError,ValueError):
        for i in positions:
            results[i] = {'label':'Model unavailable','tone':'neutral','score':None}
    return results

def predict(record):
    return predict_many([record])[0]


def forecast(conducted,attended,planned,target,minimum):
    if conducted<=0 or attended<0 or attended>conducted or not 0<=minimum<target<=100 or planned<conducted:
        return None
    remaining=planned-conducted
    current=100*attended/conducted
    def status(pct):
        if pct>=target: return 'Regular attendance met'
        if pct>=minimum: return 'Potential condonation band'
        return 'Below condonation minimum'
    needed=max(0,(target*planned+99)//100-attended)
    cond_needed=max(0,(minimum*planned+99)//100-attended)
    best=100*(attended+remaining)/planned
    return {'current':round(current,1),'remaining':remaining,'best':round(best,1),'trend':round(current,1),'needed':needed,'cond_needed':cond_needed,'possible':needed<=remaining,'cond_possible':cond_needed<=remaining,'current_status':status(current),'trend_status':status(current),'best_status':status(best),'target':target,'minimum':minimum,'planned':planned}

def metrics():
    try: return json.loads((ROOT/'ml'/'metrics.json').read_text())
    except (OSError,ValueError): return {}

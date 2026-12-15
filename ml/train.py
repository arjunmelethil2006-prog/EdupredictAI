from pathlib import Path
import argparse, json
import pandas as pd
import joblib
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
ROOT=Path(__file__).resolve().parents[1]
FEATURES=['attendance_percentage','internal_marks_out_of_40','assignment_marks_out_of_20']
LABELS=['At Risk','Needs Attention','Not at Risk']
def train(csv_path):
    df=pd.read_csv(csv_path).dropna(subset=FEATURES+['risk_status']).copy()
    for col,maxval in zip(FEATURES,[100,40,20]):
        df[col]=pd.to_numeric(df[col],errors='coerce')
        df=df[df[col].between(0,maxval)]
    df=df[df.risk_status.isin(LABELS)]
    if 'student_id' in df: df=df.drop_duplicates('student_id')
    if set(df.risk_status)!=set(LABELS): raise ValueError('All three risk labels are required.')
    X=df[FEATURES]; y=df.risk_status
    X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
    model=RandomForestClassifier(n_estimators=200,min_samples_leaf=3,class_weight='balanced',random_state=42,n_jobs=-1)
    model.fit(X_train,y_train)
    pred=model.predict(X_test)
    metrics={'dataset':'Synthetic student data','rows':len(df),'train_rows':len(X_train),'test_rows':len(X_test),'accuracy':accuracy_score(y_test,pred),'labels':LABELS,'confusion_matrix':confusion_matrix(y_test,pred,labels=LABELS).tolist(),'classification_report':classification_report(y_test,pred,labels=LABELS,output_dict=True,zero_division=0),'sklearn_version':sklearn.__version__,'features':FEATURES,'class_counts':{k:int(v) for k,v in y.value_counts().items()}}
    joblib.dump(model,ROOT/'ml'/'risk_model.joblib',compress=3)
    (ROOT/'ml'/'metrics.json').write_text(json.dumps(metrics,indent=2))
    print(json.dumps(metrics,indent=2))
    return metrics
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--csv',type=Path,default=ROOT/'data'/'student_risk_training_data_1000.csv'); args=parser.parse_args(); train(args.csv)

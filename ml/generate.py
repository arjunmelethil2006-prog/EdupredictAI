"""Generate fictional, rule-labelled data for software demonstrations only."""
import random, csv
from pathlib import Path
def generate():
    rng=random.Random(42)
    path=Path(__file__).resolve().parents[1]/'data'/'student_risk_training_data_1000.csv'
    path.parent.mkdir(exist_ok=True)
    with path.open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['student_id','attendance_percentage','internal_marks_out_of_40','assignment_marks_out_of_20','risk_status'])
        for i in range(1000):
            a=round(rng.uniform(45,100),1); m=rng.randint(5,40); s=rng.randint(4,20)
            label='At Risk' if a<60 or m<15 or s<8 else 'Needs Attention' if a<75 or m<25 or s<14 else 'Not at Risk'
            w.writerow([f'DEMO{i:04}',a,m,s,label])
    return path
if __name__=='__main__': print(generate())

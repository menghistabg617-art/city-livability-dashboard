import pandas as pd
from ydata_profiling import ProfileReport

df = pd.read_csv('C:/Users/mengh/Documents/courses/ds3500_priv/Final-Project-DS3500/3500_final_proj/full_data.csv')
#df.info()

profile = ProfileReport(df, title="Full Data Report")
profile.to_file("full_data_report.html")
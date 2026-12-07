import requests,pathlib
p=pathlib.Path('womble_ci');p.mkdir(exist_ok=True)
u='https://www.womblebonddickinson.com/uk/people-search?title=&field_last_name_value=&office=&field_related_sectors_target_id=&field_related_services_target_id=707&field_job_title_target_id=&field_bar_admissions_filter_target_id=All'
r=requests.get(u,timeout=40,headers={'User-Agent':'Mozilla/5.0'}); print(r.status_code,len(r.content));r.raise_for_status();(p/'probe.html').write_bytes(r.content)

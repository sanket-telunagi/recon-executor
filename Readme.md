# a good start for recons 
- currently working end to end 
- create config for each recon, table names, columns to update, insert query params, volume
- trigger recon by 
```python
python trigger_recon.py <recon_name>
```
- run and monitor it by 
```python 
python worker.py
```



# things to add
- final summary of runs
- change the logic from insertion to updation
- send the summary to mails
- create configs for all recons in a way that no mannual intervention or update needed
- create final result excel for recons and send it though mail 
- parallel and efficient execution 



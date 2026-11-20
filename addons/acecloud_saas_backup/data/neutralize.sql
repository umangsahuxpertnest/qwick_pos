-- A neutralised copy (test / staging) must never upload into, or prune, the
-- production bucket.
UPDATE acecloud_saas_storage
   SET state = 'draft';
UPDATE acecloud_saas_backup_process
   SET state = 'cancel',
       run_requested = false
 WHERE state != 'cancel';

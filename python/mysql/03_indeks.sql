USE bilProje;
CREATE INDEX ix_bulgu_sorun_kaynak ON bulgu(sorun,sebep_repo_id,tarama_id);

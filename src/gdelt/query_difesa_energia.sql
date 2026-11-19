-- Serie giornaliere di tono e volume delle notizie su DIFESA ed ENERGIA
-- Periodo: 1/1/2018 - 31/10/2026, giorni in ora italiana
-- Eseguita su BigQuery il 19/11/2026

WITH articoli AS (
  SELECT
    DATE(SAFE.PARSE_TIMESTAMP('%Y%m%d%H%M%S', CAST(DATE AS STRING)), 'Europe/Rome') AS giorno,
    IFNULL(REGEXP_CONTAINS(Themes, r'(^|;)(ARMEDCONFLICT|MILITARY)(;|$)'), FALSE)
      AND IFNULL(REGEXP_CONTAINS(Locations, r'#(RS|UP)#'), FALSE) AS difesa,
    IFNULL(REGEXP_CONTAINS(Themes, r'(^|;)(ENV_NATURALGAS|ENV_OIL)(;|$)'), FALSE) AS energia,
    SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tono,
    SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(1)] AS FLOAT64) AS tono_pos,
    SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(2)] AS FLOAT64) AS tono_neg
  FROM `gdelt-bq.gdeltv2.gkg_partitioned`
  WHERE _PARTITIONTIME BETWEEN TIMESTAMP('2017-12-31') AND TIMESTAMP('2026-10-31')
)
SELECT
  giorno,
  COUNT(*) AS n_totale,
  COUNTIF(difesa)                        AS dif_n_articoli,
  SAFE_DIVIDE(COUNTIF(difesa), COUNT(*)) AS dif_volume_relativo,
  AVG(IF(difesa, tono, NULL))            AS dif_tono_medio,
  STDDEV(IF(difesa, tono, NULL))         AS dif_tono_dev_std,
  AVG(IF(difesa, tono_pos, NULL))        AS dif_tono_positivo,
  AVG(IF(difesa, tono_neg, NULL))        AS dif_tono_negativo,
  COUNTIF(energia)                        AS en_n_articoli,
  SAFE_DIVIDE(COUNTIF(energia), COUNT(*)) AS en_volume_relativo,
  AVG(IF(energia, tono, NULL))            AS en_tono_medio,
  STDDEV(IF(energia, tono, NULL))         AS en_tono_dev_std,
  AVG(IF(energia, tono_pos, NULL))        AS en_tono_positivo,
  AVG(IF(energia, tono_neg, NULL))        AS en_tono_negativo
FROM articoli
GROUP BY giorno
HAVING giorno BETWEEN DATE '2018-01-01' AND DATE '2026-10-31'
ORDER BY giorno

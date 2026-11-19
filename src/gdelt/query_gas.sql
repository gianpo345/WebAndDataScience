-- Serie giornaliera di tono e volume delle notizie sul GAS NATURALE
-- Periodo: 1/1/2018 - 31/10/2026, giorni in ora italiana

WITH articoli AS (
  SELECT
    DATE(SAFE.PARSE_TIMESTAMP('%Y%m%d%H%M%S', CAST(DATE AS STRING)), 'Europe/Rome') AS giorno,

    -- Gas: articoli con il tema ENV_NATURALGAS (nessun filtro geografico, come per l'energia)
    IFNULL(REGEXP_CONTAINS(Themes, r'(^|;)ENV_NATURALGAS(;|$)'), FALSE) AS gas,

    SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tono,
    SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(1)] AS FLOAT64) AS tono_pos,
    SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(2)] AS FLOAT64) AS tono_neg
  FROM gdelt-bq.gdeltv2.gkg_partitioned
  WHERE _PARTITIONTIME BETWEEN TIMESTAMP('2017-12-31') AND TIMESTAMP('2026-10-31')
)

SELECT
  giorno,
  COUNT(*)                             AS n_totale,
  COUNTIF(gas)                         AS gas_n_articoli,
  SAFE_DIVIDE(COUNTIF(gas), COUNT(*))  AS gas_volume_relativo,
  AVG(IF(gas, tono, NULL))             AS gas_tono_medio,
  STDDEV(IF(gas, tono, NULL))          AS gas_tono_dev_std,
  AVG(IF(gas, tono_pos, NULL))         AS gas_tono_positivo,
  AVG(IF(gas, tono_neg, NULL))         AS gas_tono_negativo
FROM articoli
GROUP BY giorno
HAVING giorno BETWEEN DATE '2018-01-01' AND DATE '2026-10-31'
ORDER BY giorno
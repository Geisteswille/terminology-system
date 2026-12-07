-- Demo schema for the multilingual term retrieval framework.
-- Tables match backend/query_service.py expectations.

CREATE DATABASE IF NOT EXISTS term_demo
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE term_demo;

CREATE TABLE IF NOT EXISTS category_term (
  id INT PRIMARY KEY,
  category_name VARCHAR(64) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS concept (
  id INT PRIMARY KEY,
  concept_label VARCHAR(128) NOT NULL,
  category_id INT NOT NULL,
  UNIQUE KEY uk_concept_label (concept_label),
  KEY idx_category_id (category_id),
  CONSTRAINT fk_concept_category
    FOREIGN KEY (category_id) REFERENCES category_term (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS medical_translations (
  concept_id INT NOT NULL,
  lang VARCHAR(8) NOT NULL,
  meaning VARCHAR(255) NOT NULL,
  PRIMARY KEY (concept_id, lang),
  CONSTRAINT fk_translation_concept
    FOREIGN KEY (concept_id) REFERENCES concept (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

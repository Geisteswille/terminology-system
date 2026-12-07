USE term_demo;

DELETE FROM medical_translations;
DELETE FROM concept;
DELETE FROM category_term;

INSERT INTO category_term (id, category_name) VALUES
  (1, '中药类'),
  (2, '方剂类'),
  (3, '诊断类'),
  (4, '治疗类'),
  (5, '内科疾病'),
  (6, '针灸类'),
  (7, '基础理论'),
  (8, '医史文献'),
  (9, '推拿养生康复类');

INSERT INTO concept (id, concept_label, category_id) VALUES
  (1,  '演示本草甲', 1),
  (2,  '演示本草乙', 1),
  (3,  '演示本草丙', 1),
  (4,  '演示方剂甲', 2),
  (5,  '演示方剂乙', 2),
  (6,  '演示方剂丙', 2),
  (7,  '演示证候甲', 3),
  (8,  '演示证候乙', 3),
  (9,  '演示证候丙', 3),
  (10, '演示治法甲', 4),
  (11, '演示治法乙', 4),
  (12, '演示治法丙', 4),
  (13, '演示病名甲', 5),
  (14, '演示病名乙', 5),
  (15, '演示病名丙', 5),
  (16, '演示穴位甲', 6),
  (17, '演示穴位乙', 6),
  (18, '演示经络甲', 6),
  (19, '演示理论甲', 7),
  (20, '演示理论乙', 7),
  (21, '演示理论丙', 7),
  (22, '演示文献甲', 8),
  (23, '演示文献乙', 8),
  (24, '演示功法甲', 9),
  (25, '演示功法乙', 9),
  (26, '演示手法甲', 9);

INSERT INTO medical_translations (concept_id, lang, meaning) VALUES
  (1, 'zh', '演示本草甲'), (1, 'en', 'Demo Herb Alpha'), (1, 'ar', 'عشب تجريبي أ'), (1, 'ja', 'デモ本草甲'), (1, 'ko', '데모 본초 갑'), (1, 'fr', 'Herbe démo Alpha'),
  (2, 'zh', '演示本草乙'), (2, 'en', 'Demo Herb Beta'), (2, 'ar', 'عشب تجريبي ب'), (2, 'ja', 'デモ本草乙'), (2, 'ko', '데모 본초 을'), (2, 'fr', 'Herbe démo Beta'),
  (3, 'zh', '演示本草丙'), (3, 'en', 'Demo Herb Gamma'), (3, 'ar', 'عشب تجريبي ج'), (3, 'ja', 'デモ本草丙'), (3, 'ko', '데모 본초 병'), (3, 'fr', 'Herbe démo Gamma'),
  (4, 'zh', '演示方剂甲'), (4, 'en', 'Demo Formula Alpha'), (4, 'ar', 'صيغة تجريبية أ'), (4, 'ja', 'デモ方剤甲'), (4, 'ko', '데모 방제 갑'), (4, 'fr', 'Formule démo Alpha'),
  (5, 'zh', '演示方剂乙'), (5, 'en', 'Demo Formula Beta'), (5, 'ar', 'صيغة تجريبية ب'), (5, 'ja', 'デモ方剤乙'), (5, 'ko', '데모 방제 을'), (5, 'fr', 'Formule démo Beta'),
  (6, 'zh', '演示方剂丙'), (6, 'en', 'Demo Formula Gamma'), (6, 'ar', 'صيغة تجريبية ج'), (6, 'ja', 'デモ方剤丙'), (6, 'ko', '데모 방제 병'), (6, 'fr', 'Formule démo Gamma'),
  (7, 'zh', '演示证候甲'), (7, 'en', 'Demo Syndrome Alpha'), (7, 'ar', 'متلازمة تجريبية أ'), (7, 'ja', 'デモ証候甲'), (7, 'ko', '데모 증후 갑'), (7, 'fr', 'Syndrome démo Alpha'),
  (8, 'zh', '演示证候乙'), (8, 'en', 'Demo Syndrome Beta'), (8, 'ar', 'متلازمة تجريبية ب'), (8, 'ja', 'デモ証候乙'), (8, 'ko', '데모 증후 을'), (8, 'fr', 'Syndrome démo Beta'),
  (9, 'zh', '演示证候丙'), (9, 'en', 'Demo Syndrome Gamma'), (9, 'ar', 'متلازمة تجريبية ج'), (9, 'ja', 'デモ証候丙'), (9, 'ko', '데모 증후 병'), (9, 'fr', 'Syndrome démo Gamma'),
  (10, 'zh', '演示治法甲'), (10, 'en', 'Demo Therapy Alpha'), (10, 'ar', 'علاج تجريبي أ'), (10, 'ja', 'デモ治法甲'), (10, 'ko', '데모 치법 갑'), (10, 'fr', 'Thérapie démo Alpha'),
  (11, 'zh', '演示治法乙'), (11, 'en', 'Demo Therapy Beta'), (11, 'ar', 'علاج تجريبي ب'), (11, 'ja', 'デモ治法乙'), (11, 'ko', '데모 치법 을'), (11, 'fr', 'Thérapie démo Beta'),
  (12, 'zh', '演示治法丙'), (12, 'en', 'Demo Therapy Gamma'), (12, 'ar', 'علاج تجريبي ج'), (12, 'ja', 'デモ治法丙'), (12, 'ko', '데모 치법 병'), (12, 'fr', 'Thérapie démo Gamma'),
  (13, 'zh', '演示病名甲'), (13, 'en', 'Demo Disease Alpha'), (13, 'ar', 'مرض تجريبي أ'), (13, 'ja', 'デモ病名甲'), (13, 'ko', '데모 병명 갑'), (13, 'fr', 'Maladie démo Alpha'),
  (14, 'zh', '演示病名乙'), (14, 'en', 'Demo Disease Beta'), (14, 'ar', 'مرض تجريبي ب'), (14, 'ja', 'デモ病名乙'), (14, 'ko', '데모 병명 을'), (14, 'fr', 'Maladie démo Beta'),
  (15, 'zh', '演示病名丙'), (15, 'en', 'Demo Disease Gamma'), (15, 'ar', 'مرض تجريبي ج'), (15, 'ja', 'デモ病名丙'), (15, 'ko', '데모 병명 병'), (15, 'fr', 'Maladie démo Gamma'),
  (16, 'zh', '演示穴位甲'), (16, 'en', 'Demo Point Alpha'), (16, 'ar', 'نقطة تجريبية أ'), (16, 'ja', 'デモ穴位甲'), (16, 'ko', '데모 혈위 갑'), (16, 'fr', 'Point démo Alpha'),
  (17, 'zh', '演示穴位乙'), (17, 'en', 'Demo Point Beta'), (17, 'ar', 'نقطة تجريبية ب'), (17, 'ja', 'デモ穴位乙'), (17, 'ko', '데모 혈위 을'), (17, 'fr', 'Point démo Beta'),
  (18, 'zh', '演示经络甲'), (18, 'en', 'Demo Meridian Alpha'), (18, 'ar', 'قناة تجريبية أ'), (18, 'ja', 'デモ経絡甲'), (18, 'ko', '데모 경락 갑'), (18, 'fr', 'Méridien démo Alpha'),
  (19, 'zh', '演示理论甲'), (19, 'en', 'Demo Theory Alpha'), (19, 'ar', 'نظرية تجريبية أ'), (19, 'ja', 'デモ理論甲'), (19, 'ko', '데모 이론 갑'), (19, 'fr', 'Théorie démo Alpha'),
  (20, 'zh', '演示理论乙'), (20, 'en', 'Demo Theory Beta'), (20, 'ar', 'نظرية تجريبية ب'), (20, 'ja', 'デモ理論乙'), (20, 'ko', '데모 이론 을'), (20, 'fr', 'Théorie démo Beta'),
  (21, 'zh', '演示理论丙'), (21, 'en', 'Demo Theory Gamma'), (21, 'ar', 'نظرية تجريبية ج'), (21, 'ja', 'デモ理論丙'), (21, 'ko', '데모 이론 병'), (21, 'fr', 'Théorie démo Gamma'),
  (22, 'zh', '演示文献甲'), (22, 'en', 'Demo Literature Alpha'), (22, 'ar', 'أدب تجريبي أ'), (22, 'ja', 'デモ文献甲'), (22, 'ko', '데모 문헌 갑'), (22, 'fr', 'Littérature démo Alpha'),
  (23, 'zh', '演示文献乙'), (23, 'en', 'Demo Literature Beta'), (23, 'ar', 'أدب تجريبي ب'), (23, 'ja', 'デモ文献乙'), (23, 'ko', '데모 문헌 을'), (23, 'fr', 'Littérature démo Beta'),
  (24, 'zh', '演示功法甲'), (24, 'en', 'Demo Practice Alpha'), (24, 'ar', 'تمرين تجريبي أ'), (24, 'ja', 'デモ功法甲'), (24, 'ko', '데모 공법 갑'), (24, 'fr', 'Pratique démo Alpha'),
  (25, 'zh', '演示功法乙'), (25, 'en', 'Demo Practice Beta'), (25, 'ar', 'تمرين تجريبي ب'), (25, 'ja', 'デモ功法乙'), (25, 'ko', '데모 공법 을'), (25, 'fr', 'Pratique démo Beta'),
  (26, 'zh', '演示手法甲'), (26, 'en', 'Demo Technique Alpha'), (26, 'ar', 'تقنية تجريبية أ'), (26, 'ja', 'デモ手法甲'), (26, 'ko', '데모 수법 갑'), (26, 'fr', 'Technique démo Alpha');

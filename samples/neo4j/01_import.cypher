// Demo one-hop graph. Node property `label` must match MySQL concept.concept_label.
// Clear previous demo graph (safe for a fresh demo database).
MATCH (n:Concept) DETACH DELETE n;

CREATE (:Concept {label: '演示本草甲'});
CREATE (:Concept {label: '演示本草乙'});
CREATE (:Concept {label: '演示本草丙'});
CREATE (:Concept {label: '演示方剂甲'});
CREATE (:Concept {label: '演示方剂乙'});
CREATE (:Concept {label: '演示方剂丙'});
CREATE (:Concept {label: '演示证候甲'});
CREATE (:Concept {label: '演示证候乙'});
CREATE (:Concept {label: '演示证候丙'});
CREATE (:Concept {label: '演示治法甲'});
CREATE (:Concept {label: '演示治法乙'});
CREATE (:Concept {label: '演示治法丙'});
CREATE (:Concept {label: '演示病名甲'});
CREATE (:Concept {label: '演示病名乙'});
CREATE (:Concept {label: '演示病名丙'});
CREATE (:Concept {label: '演示穴位甲'});
CREATE (:Concept {label: '演示穴位乙'});
CREATE (:Concept {label: '演示经络甲'});
CREATE (:Concept {label: '演示理论甲'});
CREATE (:Concept {label: '演示理论乙'});
CREATE (:Concept {label: '演示理论丙'});
CREATE (:Concept {label: '演示文献甲'});
CREATE (:Concept {label: '演示文献乙'});
CREATE (:Concept {label: '演示功法甲'});
CREATE (:Concept {label: '演示功法乙'});
CREATE (:Concept {label: '演示手法甲'});

MATCH (a:Concept {label: '演示方剂甲'}), (b:Concept {label: '演示本草甲'})
CREATE (a)-[:CONTAINS {confidence: 0.91}]->(b);
MATCH (a:Concept {label: '演示方剂甲'}), (b:Concept {label: '演示本草乙'})
CREATE (a)-[:CONTAINS {confidence: 0.84}]->(b);
MATCH (a:Concept {label: '演示方剂乙'}), (b:Concept {label: '演示本草丙'})
CREATE (a)-[:CONTAINS {confidence: 0.88}]->(b);
MATCH (a:Concept {label: '演示证候甲'}), (b:Concept {label: '演示治法甲'})
CREATE (a)-[:TREATED_BY {confidence: 0.9}]->(b);
MATCH (a:Concept {label: '演示证候乙'}), (b:Concept {label: '演示治法乙'})
CREATE (a)-[:TREATED_BY {confidence: 0.86}]->(b);
MATCH (a:Concept {label: '演示病名甲'}), (b:Concept {label: '演示证候甲'})
CREATE (a)-[:PRESENTS_AS {confidence: 0.8}]->(b);
MATCH (a:Concept {label: '演示病名乙'}), (b:Concept {label: '演示证候乙'})
CREATE (a)-[:PRESENTS_AS {confidence: 0.78}]->(b);
MATCH (a:Concept {label: '演示穴位甲'}), (b:Concept {label: '演示经络甲'})
CREATE (a)-[:BELONGS_TO {confidence: 0.95}]->(b);
MATCH (a:Concept {label: '演示穴位乙'}), (b:Concept {label: '演示经络甲'})
CREATE (a)-[:BELONGS_TO {confidence: 0.93}]->(b);
MATCH (a:Concept {label: '演示理论甲'}), (b:Concept {label: '演示理论乙'})
CREATE (a)-[:RELATED_TO {confidence: 0.7}]->(b);
MATCH (a:Concept {label: '演示文献甲'}), (b:Concept {label: '演示理论甲'})
CREATE (a)-[:DISCUSSES {confidence: 0.75}]->(b);
MATCH (a:Concept {label: '演示功法甲'}), (b:Concept {label: '演示手法甲'})
CREATE (a)-[:USES {confidence: 0.82}]->(b);
MATCH (a:Concept {label: '演示治法丙'}), (b:Concept {label: '演示方剂丙'})
CREATE (a)-[:USES_FORMULA {confidence: 0.77}]->(b);

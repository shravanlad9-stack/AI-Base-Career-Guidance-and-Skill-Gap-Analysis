import time
import os
import csv
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.skill_extractor import SkillExtractor
from ml.career_matcher import CareerMatcher
from ml.skill_gap import SkillGapAnalyzer
from ml.roadmap_generator import RoadmapGenerator

def run_performance_benchmarks():
    print("==================================================")
    print("RUNNING SYSTEM PERFORMANCE BENCHMARKS")
    print("==================================================")

    results = []

    # 1. Benchmark NLP Skill Extraction
    sample_text = "Experienced Software Engineer proficient in Python, SQL, Pandas, Scikit-learn, Machine Learning, and Docker."
    start = time.time()
    extractor = SkillExtractor()
    extracted = extractor.extract_skills(sample_text)
    latency_nlp = round((time.time() - start) * 1000, 2)
    results.append({'Operation': 'NLP Skill Extraction', 'Latency_ms': latency_nlp, 'Status': 'PASS'})
    print(f"NLP Skill Extraction:        {latency_nlp} ms ({len(extracted)} skills extracted)")

    # 2. Benchmark Career Recommendation Engine
    matcher = CareerMatcher()
    start = time.time()
    rec_result = matcher.evaluate_user_for_careers(user_id=1)
    latency_match = round((time.time() - start) * 1000, 2)
    results.append({'Operation': 'AI Career Recommendation', 'Latency_ms': latency_match, 'Status': 'PASS'})
    print(f"AI Career Recommendation:    {latency_match} ms")

    # 3. Benchmark Skill Gap Analysis
    analyzer = SkillGapAnalyzer()
    start = time.time()
    gap_result = analyzer.analyze_skill_gap(user_id=1, career_id=10)
    latency_gap = round((time.time() - start) * 1000, 2)
    results.append({'Operation': 'Skill Gap Analysis', 'Latency_ms': latency_gap, 'Status': 'PASS'})
    print(f"Skill Gap Analysis:          {latency_gap} ms")

    # 4. Benchmark Roadmap Generation
    generator = RoadmapGenerator()
    start = time.time()
    roadmap_result = generator.generate_roadmap(user_id=1, career_id=10)
    latency_roadmap = round((time.time() - start) * 1000, 2)
    results.append({'Operation': 'Learning Roadmap Generation', 'Latency_ms': latency_roadmap, 'Status': 'PASS'})
    print(f"Learning Roadmap Generation: {latency_roadmap} ms")

    # Save to CSV
    output_dir = os.path.join(BASE_DIR, 'results')
    os.makedirs(output_dir, exist_ok=True)
    csv_path = os.path.join(output_dir, 'performance_benchmark.csv')

    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['Operation', 'Latency_ms', 'Status'])
        writer.writeheader()
        writer.writerows(results)

    print("==================================================")
    print(f"PERFORMANCE BENCHMARK SAVED TO: {csv_path}")
    print("==================================================")

if __name__ == '__main__':
    run_performance_benchmarks()

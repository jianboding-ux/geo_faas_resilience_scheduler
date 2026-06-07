from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.baseline import simulate_baseline
from src.data_generator import GeneratorConfig, generate_synthetic_data
from src.evaluation import summarize_results
from src.model import simulate_predictive_scheduler, train_latency_predictor
from src.preprocessing import create_training_table, train_test_tables


def test_data_generation_shapes():
    requests, functions, regions = generate_synthetic_data(GeneratorConfig(n_requests=100, n_functions=8, n_tenants=5, seed=7))
    assert len(requests) == 100
    assert len(functions) == 8
    assert set(regions["region"]) == {"us-east", "us-west", "us-central", "us-gov-sim"}
    assert "deadline_ms" in requests.columns


def test_end_to_end_small_run():
    requests, _, regions = generate_synthetic_data(GeneratorConfig(n_requests=250, n_functions=10, n_tenants=6, seed=9))
    table = create_training_table(requests, regions)
    train, test = train_test_tables(table, test_size=0.3, seed=9)
    predictor = train_latency_predictor(train, test)
    eval_ids = test["request_id"].drop_duplicates().head(50)
    eval_requests = requests[requests["request_id"].isin(eval_ids)]
    base = simulate_baseline(eval_requests, regions)
    improved = simulate_predictive_scheduler(eval_requests, regions, predictor)
    summary = summarize_results(__import__("pandas").concat([base, improved], ignore_index=True))
    assert len(summary) == 2
    assert predictor.mae_ms > 0
    assert base["latency_ms"].notna().all()
    assert improved["latency_ms"].notna().all()

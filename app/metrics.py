from prometheus_client import Counter, Histogram

documents_ingested_total = Counter(
    "documents_ingested_total",
    "Total number of documents ingested"
)

queries_total = Counter(
    "queries_total",
    "Total number of queries"
)

query_latency = Histogram(
    "query_latency_seconds",
    "Query latency in seconds"
)

embedding_latency = Histogram(
    "embedding_latency_seconds",
    "Embedding generation latency in seconds"
)

llm_latency = Histogram(
    "llm_latency_seconds",
    "LLM generation latency in seconds"
)
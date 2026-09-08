# TODO: Exclude non-retryable errors once their cases and handling are defined.
TASK_RETRY_OPTIONS = {
    "autoretry_for": (Exception,),
    "max_retries": 3,
    "retry_backoff": 5,
    "retry_jitter": False,
}

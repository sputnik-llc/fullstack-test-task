TASK_RETRY_OPTIONS = {
    "autoretry_for": (Exception,),
    "max_retries": 3,
    "retry_backoff": 5,
    "retry_jitter": False,
}

import os
import resource

bind = '0.0.0.0:8000'
workers = 2
timeout = 30
worker_memory_limit = int(os.environ.get('PDF_WORKER_MEMORY_BYTES', '0'))


def post_fork(server, worker):
    if worker_memory_limit:
        resource.setrlimit(resource.RLIMIT_AS, (worker_memory_limit, worker_memory_limit))

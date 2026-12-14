import logging
import re


class RedactTickets(logging.Filter):
    def filter(self, record):
        def redact(value):
            return (
                re.sub(r"([?&](?:token|ticket)=)[^\s\"'&]+", r"\1[redacted]", value)
                if isinstance(value, str)
                else value
            )

        record.msg = redact(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(redact(value) for value in record.args)
        elif isinstance(record.args, dict):
            record.args = {key: redact(value) for key, value in record.args.items()}
        return True


def protect_websocket_logs():
    logger = logging.getLogger("uvicorn.error")
    if not any(isinstance(item, RedactTickets) for item in logger.filters):
        logger.addFilter(RedactTickets())

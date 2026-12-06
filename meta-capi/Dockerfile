FROM python:3.13-alpine
WORKDIR /app
COPY meta-capi/server.py ./server.py
RUN addgroup -S app && adduser -S -G app app
USER app
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:8080/health || exit 1
CMD ["python", "server.py"]

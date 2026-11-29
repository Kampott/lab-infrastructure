FROM mcr.microsoft.com/playwright:v1.63.0-noble

RUN npm install -g playwright@1.63.0 @playwright/test@1.63.0

WORKDIR /work

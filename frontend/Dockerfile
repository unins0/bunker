FROM node:22-alpine AS builder

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .
RUN npx vite build

FROM nginx:alpine-slim
COPY --from=builder /app/dist /usr/share/nginx/html

RUN echo $'server {\n\
listen 80;\n\
root /usr/share/nginx/html;\n\
index index.html;\n\
\n\
# Security headers\nadd_header X-Frame-Options "SAMEORIGIN" always;\n\
add_header X-Content-Type-Options "nosniff" always;\n\
add_header X-XSS-Protection "1; mode=block" always;\n\
add_header Referrer-Policy "strict-origin-when-cross-origin" always;\n\
add_header Content-Security-Policy "default-src \'self\'; style-src \'self\' \'unsafe-inline\'; script-src \'self\'; connect-src \'self\' ws: wss:; img-src \'self\' data:; font-src \'self\';" always;\n\
\n\
location / {\n\
try_files $uri $uri/ /index.html;\n\
}\n\
location /api/ {\n\
proxy_pass http://backend:8000;\n\
proxy_set_header Host $host;\n\
proxy_set_header X-Real-IP $remote_addr;\n\
proxy_read_timeout 60s;\n\
}\n\
location /ws {\n\
proxy_pass http://backend:8000;\n\
proxy_http_version 1.1;\n\
proxy_set_header Upgrade $http_upgrade;\n\
proxy_set_header Connection "Upgrade";\n\
proxy_set_header Host $host;\n\
proxy_read_timeout 86400s;\n\
}\n\
}' > /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
# Build stage
FROM node:lts-alpine as build-stage
WORKDIR /app
COPY . .

RUN npm install

RUN npm run build

# Production stage
FROM nginx:stable-alpine as production-stage
RUN rm /etc/nginx/conf.d/default.conf

# Copy your custom Nginx configuration file into the container.
# This file will be used instead of the default one.
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build-stage /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
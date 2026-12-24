pipeline {
    agent any

    parameters {
        booleanParam(name: 'RUN_CLEANUP', defaultValue: false,
                     description: 'Run the Cleanup stage at the end of the pipeline')
        string(name: 'CLEANUP_DELAY', defaultValue: '300',
               description: 'Seconds to wait before cleanup (time for verification)')
    }

    environment {
        DOCKERHUB_USER = 'alinaraza'
        IMAGE_TAG      = "${BUILD_NUMBER}"
        SERVICES       = 'user-service product-service frontend'
    }

    stages {

        stage('Code Fetch') {
            steps {
                checkout scm
                sh '''
                    echo "Repository : $(git config --get remote.origin.url)"
                    echo "Branch     : ${GIT_BRANCH}"
                    echo "Commit     : $(git rev-parse --short HEAD)"
                    echo "Author     : $(git log -1 --pretty=format:'%an')"
                    echo "Message    : $(git log -1 --pretty=format:'%s')"
                    echo "Checkout status:"
                    git status
                '''
            }
        }

        stage('Build') {
            steps {
                script {
                    for (String svc : env.SERVICES.split(' ')) {
                        echo "Building ${svc}"
                        docker.image('python:3.11-slim').inside('-e HOME=/tmp') {
                            sh """
                                cd ${svc}
                                python -m venv .venv
                                .venv/bin/pip install -q -r requirements.txt
                                .venv/bin/python -m py_compile app.py
                                echo "${svc}: build successful"
                            """
                        }
                    }
                }
            }
        }

        stage('Unit Test') {
            steps {
                script {
                    sh 'mkdir -p reports'
                    for (String svc : env.SERVICES.split(' ')) {
                        docker.image('python:3.11-slim').inside('-e HOME=/tmp') {
                            sh "cd ${svc} && .venv/bin/python -m pytest tests -v --junitxml=../reports/${svc}-unit.xml"
                        }
                    }
                }
            }
            post {
                always { junit 'reports/*-unit.xml' }
            }
        }

        stage('Docker Image') {
            steps {
                script {
                    docker.withRegistry('', 'dockerhub-creds') {
                        for (String svc : env.SERVICES.split(' ')) {
                            def img = docker.build("${DOCKERHUB_USER}/${svc}:${IMAGE_TAG}", "./${svc}")
                            img.push()
                            img.push('latest')
                        }
                    }
                }
                sh 'docker images | grep ${DOCKERHUB_USER}'
            }
        }

        stage('Kubernetes Deploy') {
            steps {
                sh '''
                    rm -rf k8s-rendered && cp -r k8s k8s-rendered
                    sed -i "s|DOCKERHUB_USER|${DOCKERHUB_USER}|g; s|IMAGE_TAG|${IMAGE_TAG}|g" k8s-rendered/*.yaml
                    kubectl apply -f k8s-rendered/
                    kubectl rollout status deployment/mysql --timeout=300s
                    kubectl rollout status deployment/user-service --timeout=300s
                    kubectl rollout status deployment/product-service --timeout=300s
                    kubectl rollout status deployment/frontend --timeout=300s
                    kubectl get deployments,pods,svc,hpa,pv,pvc -o wide
                '''
            }
        }

        stage('Functional Test') {
            steps {
                sh '''
                    SEL=selenium-${BUILD_NUMBER}
                    docker rm -f $SEL 2>/dev/null || true
                    docker run -d --name $SEL --network minikube --shm-size=2g selenium/standalone-chrome:latest
                    for i in $(seq 1 30); do
                        docker exec $SEL curl -s localhost:4444/status | grep -q '"ready": true' && break
                        sleep 3
                    done
                    rm -rf functional-tests/reports functional-tests/screenshots
                    docker run --rm --network minikube -u $(id -u):$(id -g) -e HOME=/tmp \
                        -v "$WORKSPACE/functional-tests":/tests -w /tests \
                        -e APP_URL=http://$(minikube ip):30080 \
                        -e SELENIUM_URL=http://$SEL:4444/wd/hub \
                        python:3.11-slim sh -c "pip install --user -q -r requirements.txt && \
                        python -m pytest -v --junitxml=reports/functional.xml \
                        --html=reports/functional.html --self-contained-html"
                '''
            }
            post {
                always {
                    junit 'functional-tests/reports/functional.xml'
                    publishHTML(target: [reportDir: 'functional-tests/reports',
                                         reportFiles: 'functional.html',
                                         reportName: 'Functional Test Report',
                                         keepAll: true, alwaysLinkToLastBuild: true,
                                         allowMissing: true])
                    archiveArtifacts artifacts: 'functional-tests/screenshots/*.png', allowEmptyArchive: true
                    sh 'docker rm -f selenium-${BUILD_NUMBER} || true'
                }
            }
        }

        stage('Monitoring') {
            steps {
                sh '''
                    helm repo add prometheus-community https://prometheus-community.github.io/helm-charts || true
                    helm repo update
                    helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
                        -n monitoring --create-namespace \
                        -f monitoring/prometheus-values.yaml --wait --timeout 15m
                    kubectl apply -f monitoring/servicemonitor.yaml
                    kubectl get pods -n monitoring
                    echo "Run scripts/access_services.sh to open Grafana (3000) and Prometheus (9090)"
                '''
            }
        }

        stage('Cleanup') {
            when { expression { return params.RUN_CLEANUP } }
            steps {
                sh '''
                    echo "Waiting ${CLEANUP_DELAY} seconds before cleanup..."
                    sleep ${CLEANUP_DELAY}

                    echo "Removing Kubernetes application resources"
                    kubectl delete -f monitoring/servicemonitor.yaml --ignore-not-found
                    kubectl delete -f k8s-rendered/ --ignore-not-found

                    echo "Removing Prometheus and Grafana"
                    helm uninstall monitoring -n monitoring || true
                    kubectl delete namespace monitoring --ignore-not-found

                    echo "Removing Docker containers and images"
                    docker ps -a --filter "name=selenium" -q | xargs -r docker rm -f
                    for s in ${SERVICES}; do
                        docker images "${DOCKERHUB_USER}/$s" -q | sort -u | xargs -r docker rmi -f
                    done
                    docker image prune -f
                '''
            }
        }
    }

    post {
        success { echo 'Pipeline completed successfully.' }
        failure { echo 'Pipeline failed. Later stages were skipped. Check the console output.' }
    }
}

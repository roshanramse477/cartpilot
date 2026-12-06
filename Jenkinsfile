pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds(); timeout(time: 30, unit: 'MINUTES') }
  environment {
    AWS_REGION   = 'ap-southeast-2'
    ECR_REPO     = 'cartpilot'
    IMAGE_TAG    = "${BUILD_NUMBER}"
    GEMINI_MODEL = 'gemini-3.5-flash-lite'
  }
  stages {
    stage('Checkout') { steps { checkout scm } }

    stage('Build image') {
      steps { sh 'docker build -t $ECR_REPO:$IMAGE_TAG .' }
    }

    stage('Test') {
      steps {
        sh '''
          docker run --rm \
            -v "$WORKSPACE/tests:/srv/tests:ro" \
            -v "$WORKSPACE/pytest.ini:/srv/pytest.ini:ro" \
            $ECR_REPO:$IMAGE_TAG python -m pytest -q
        '''
      }
    }

    stage('Push to ECR') {
      steps {
        sh '''
          ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
          REGISTRY=$ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
          aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $REGISTRY
          docker tag $ECR_REPO:$IMAGE_TAG $REGISTRY/$ECR_REPO:$IMAGE_TAG
          docker tag $ECR_REPO:$IMAGE_TAG $REGISTRY/$ECR_REPO:latest
          docker push $REGISTRY/$ECR_REPO:$IMAGE_TAG
          docker push $REGISTRY/$ECR_REPO:latest
        '''
      }
    }

    stage('Deploy') {
      steps {
        withCredentials([string(credentialsId: 'gemini-api-key', variable: 'GOOGLE_API_KEY')]) {
          sh '''
            docker rm -f cartpilot-app >/dev/null 2>&1 || true
            docker run -d --name cartpilot-app --restart unless-stopped -p 80:8080 \
              -e APP_ENV=prod -e STORAGE_BACKEND=dynamodb -e AWS_REGION=$AWS_REGION \
              -e GEMINI_MODEL=$GEMINI_MODEL -e GOOGLE_API_KEY="$GOOGLE_API_KEY" \
              $ECR_REPO:$IMAGE_TAG
            for i in $(seq 1 20); do
              if curl -fsS http://localhost/health; then echo; echo "Deployed build $IMAGE_TAG"; exit 0; fi
              sleep 3
            done
            docker logs cartpilot-app --tail 50
            exit 1
          '''
        }
      }
    }
  }
  post { always { sh 'docker image prune -af --filter "until=1h" || true' } }
}

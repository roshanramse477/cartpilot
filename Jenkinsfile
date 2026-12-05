pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds(); timeout(time: 30, unit: 'MINUTES') }
  environment {
    AWS_REGION = 'ap-southeast-2'
    ECR_REPO   = 'cartpilot'
    SERVICE    = 'cartpilot'
    IMAGE_TAG  = "${BUILD_NUMBER}"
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
        sh '''
          ARN=$(aws apprunner list-services --region $AWS_REGION \
            --query "ServiceSummaryList[?ServiceName=='$SERVICE'].ServiceArn | [0]" --output text)
          if [ -z "$ARN" ] || [ "$ARN" = "None" ]; then
            echo "App Runner service not created yet. Create it once in the console, then re-run this job."
            exit 0
          fi
          aws apprunner start-deployment --service-arn "$ARN" --region $AWS_REGION
        '''
      }
    }
  }
  post { always { sh 'docker image prune -f || true' } }
}

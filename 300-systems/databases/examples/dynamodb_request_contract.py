"""Real SDK request/serialization checks using Stubber; no AWS calls or credentials."""
from decimal import Decimal
import json
import boto3,botocore
from boto3.dynamodb.types import TypeSerializer,TypeDeserializer
from botocore.stub import Stubber
from botocore.exceptions import ParamValidationError,ClientError
from botocore.validate import validate_parameters

def typed(mapping):
    serializer=TypeSerializer()
    return {key:serializer.serialize(value) for key,value in mapping.items()}

def order_pages(client,table,tenant,user):
    """Base-table query; production callers must authorize tenant/user before calling."""
    request={'TableName':table,'KeyConditionExpression':'PK = :pk AND begins_with(SK, :prefix)',
             'ExpressionAttributeValues':typed({':pk':f'TENANT#{tenant}#USER#{user}',':prefix':'ORDER#'}),
             'ConsistentRead':True,'Limit':20,'ScanIndexForward':False}
    seen=set();decoder=TypeDeserializer()
    while True:
        response=client.query(**request)
        yield [{key:decoder.deserialize(value) for key,value in row.items()} for row in response.get('Items',[])]
        last=response.get('LastEvaluatedKey')
        if not last:return
        identity=json.dumps(last,sort_keys=True)
        if identity in seen:raise RuntimeError('repeated continuation key')
        seen.add(identity);request['ExclusiveStartKey']=last

def reservation(table,tenant,order,product,quantity,token):
    if type(quantity) is not int or quantity<=0:raise ValueError('positive integer quantity required')
    return {'ClientRequestToken':token,'TransactItems':[
        {'Put':{'TableName':table,'Item':typed({'PK':f'TENANT#{tenant}#ORDER#{order}','SK':'META','quantity':quantity}),
                'ConditionExpression':'attribute_not_exists(PK)'}},
        {'Update':{'TableName':table,'Key':typed({'PK':f'TENANT#{tenant}#PRODUCT#{product}','SK':'STOCK'}),
                   'UpdateExpression':'SET stock = stock - :q','ConditionExpression':'stock >= :q',
                   'ExpressionAttributeValues':typed({':q':quantity})}}]}

def main():
    passed=[]
    def check(name,condition):
        if not condition:raise AssertionError(name)
        passed.append(name)
    # Explicit fixture identity prevents any local profile or metadata credential lookup.
    client=boto3.client('dynamodb',region_name='us-east-1',aws_access_key_id='fixture',aws_secret_access_key='fixture')
    try:
        check('Decimal uses DynamoDB numeric wire representation',typed({'price':Decimal('12.30')})=={'price':{'N':'12.30'}})
        try:typed({'price':12.30})
        except TypeError:check('binary float rejected by serializer',True)
        else:raise AssertionError('float accepted')
        key=typed({'PK':'TENANT#a#USER#u','SK':'ORDER#2026-10-29#1'})
        base={'TableName':'Orders','KeyConditionExpression':'PK = :pk AND begins_with(SK, :prefix)',
              'ExpressionAttributeValues':typed({':pk':'TENANT#a#USER#u',':prefix':'ORDER#'}),
              'ConsistentRead':True,'Limit':20,'ScanIndexForward':False}
        with Stubber(client) as stub:
            stub.add_response('query',{'Items':[],'Count':0,'ScannedCount':20,'LastEvaluatedKey':key},base)
            stub.add_response('query',{'Items':[dict(key,amount={'N':'12.30'})],'Count':1,'ScannedCount':1},dict(base,ExclusiveStartKey=key))
            pages=list(order_pages(client,'Orders','a','u'));stub.assert_no_pending_responses()
            check('empty page continuation is followed',[len(page) for page in pages]==[0,1])
            check('typed response restored without float conversion',pages[1][0]['amount']==Decimal('12.30'))
        req=reservation('Orders','a','o','p',2,'stable-operation-1')
        check('two operations use tenant-scoped order and stock keys',len(req['TransactItems'])==2 and req['TransactItems'][0]['Put']['Item']['PK']=={'S':'TENANT#a#ORDER#o'} and req['TransactItems'][1]['Update']['Key']['PK']=={'S':'TENANT#a#PRODUCT#p'})
        with Stubber(client) as stub:
            for _ in range(2):stub.add_response('transact_write_items',{},req)
            client.transact_write_items(**req);client.transact_write_items(**req);stub.assert_no_pending_responses()
            check('retry reuses identical operation token and intent',True)
        with Stubber(client) as stub:
            stub.add_client_error('transact_write_items','TransactionCanceledException','conditional refusal',expected_params=req)
            try:client.transact_write_items(**req)
            except ClientError as error:check('conditional refusal remains an error',error.response['Error']['Code']=='TransactionCanceledException')
            else:raise AssertionError('refusal swallowed')
            stub.assert_no_pending_responses()
        try:validate_parameters({'TableName':'Orders','Limit':'twenty'},client.meta.service_model.operation_model('Query').input_shape)
        except ParamValidationError:check('SDK model rejects wrong Limit type',True)
        else:raise AssertionError('wrong parameter type accepted')
    finally:client.close()
    print(json.dumps({'checks':len(passed),'passed':passed,'boto3':boto3.__version__,'botocore':botocore.__version__,
       'scope':'Actual SDK serialization,request model and Stubber queues only. No AWS HTTP,service-side transactions,conditions,idempotency window,identity,capacity or global-table semantics executed.'},indent=2))
if __name__=='__main__':main()

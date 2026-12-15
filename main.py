from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates 
from fastapi import Form 
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

import random
import datetime 
import jwt
from datetime import datetime, timedelta , timezone
from  dotenv import load_dotenv 
import os 
import mysql.connector 
import bcrypt




#FASTAPI
app = FastAPI()
template = Jinja2Templates(directory="template")
app.mount("/static", StaticFiles(directory="static"), name="static") # browsers request comes at /static/style.css

#SECRET-KEYS
load_dotenv("seqret.env")
Secret_key = os.environ.get("SECRET_KEY")
db_password = os.environ.get ("DBPASSWORD")

#DATABASE 
db = mysql.connector.connect( 
    host="10.0.1.84",               # MySQL server address
    user="daudaws",                 # Username
    password= db_password,          # Password (optional for root)
    database="Payment_app_cloud_DB" # Database to connect to)
) 
cursor = db.cursor()





@app.get("/register")
def register(request :Request):
    return template.TemplateResponse(request=request, name="register.html")



@app.post("/register")
def register_user(request :Request, username:str = Form(), password:str = Form(), password_confirm:str = Form() ):
    
    cursor.execute("SELECT username FROM users")
    for i  in cursor.fetchall():
     if username in i :
        return(template.TemplateResponse(request=request , name = "register.html", context = {"error" : "Username already Exist"}))

    if password != password_confirm:
         return(template.TemplateResponse(request=request , name = "register.html", context = {"error" : "password does't matches"}))

    else :
        #encrypt 
        password_confirm = password_confirm.encode()
        hashed_password = bcrypt.hashpw(password=password_confirm, salt= bcrypt.gensalt())
        #add the user
        cursor.execute("""INSERT INTO users (username,password) VALUES (%s,%s)""", (username,hashed_password))

        #get the user_id
        cursor.execute("SELECT user_id FROM users WHERE username = %s", (username,))
        user_id = cursor.fetchone()[0]


        #add account nummer, user_id(FK) and 1000 kr bonus into the balance 
        cursor.execute("INSERT INTO accounts(account_number,balance, user_id) VALUES(%s,%s,%s)",(f"SE{1000 + user_id}", 1000, user_id ))

        db.commit()

        responce =  template.TemplateResponse(request=request, name = "register.html", context={"success": "Account created!"})
        
        return responce 
 
    


@app.get("/")
@app.get("/login")
def login( request : Request):
    return (template.TemplateResponse(request=request,name="login.html"))



@app.post("/login")
def cheak_cred(request :Request, username:str =Form(), password:str =Form()):

    cheakedUserName = None
    cursor.execute ("SELECT * FROM users" )
    for i in cursor.fetchall():
        if username in i:
             cheakedUserName = username
        else :
            continue 



    cheaked_password = None            
    if cheakedUserName != None:
        cursor.execute ("SELECT u.password FROM users as u WHERE u.username = %s", (cheakedUserName,) )


        database_password = cursor.fetchone()[0]
        if database_password is not None and bcrypt.checkpw(password=password.encode(),hashed_password=database_password.encode()):
            cheaked_password = database_password
        else:
            responce= template.TemplateResponse(request= request, name="login.html",context={"error" : "wrong password"})
            return responce
    else :
        responce = template.TemplateResponse(request= request, name="login.html",context={"error" : "username doesn't exist"})
        return responce




    ## encode (payload) + Hash (header+payload)
    jwttoken = jwt.encode(payload={ "username":cheakedUserName},
                          key=Secret_key, 
                          algorithm="HS256"                          
                         )

    responce = RedirectResponse("/home", status_code= 303)
    responce.set_cookie(key= "token", value= jwttoken )

    return responce 


    






@app.get("/home")
def home(request : Request):

   # Cheak JWT TOKEN 
    token = request.cookies.get("token")
    decode_value = jwt.decode(token,key = Secret_key,algorithms="HS256")
    username = decode_value.get("username")


    #get the acccount nummer and the balance 
    cursor.execute("""SELECT   a.account_number,a.balance
                        FROM users as u
                        JOIN accounts a ON u.user_id = a.user_id
                        WHERE u.username = %s""",(username,))

    data = [] 
    row = cursor.fetchall()
    for i in row :
            data.append({"account_number": i[0] , "balance": i[1]})

    responce = template.TemplateResponse(request=request, name = "home.html", context = {"accounts" : data, "username" : username})

    return responce 




@app.get("/transfer")
def transfer (request : Request):

  # Cheak JWT TOKEN 
    token = request.cookies.get("token")
    decode_value = jwt.decode(token,key = Secret_key,algorithms="HS256")
    username = decode_value.get("username")

    
    cursor.execute("""SELECT a.account_number,a.balance
                            FROM users as u
                            JOIN accounts a ON u.user_id = a.user_id
                            WHERE u.username = %s""",(username,))

    accounts = []
    for i in cursor.fetchall():
        accounts.append({"account_number" : i[0], "balance" : i[1]})

    success = request.query_params.get("success")

    responce = template.TemplateResponse(request=request, name= "transfer.html", context={"accounts" : accounts, "success" : success })
    
    return responce

    



@app.post("/transfer") 
def makeTransfer(request : Request, from_account:str =Form(),to_account:str =Form(), amount:int  =Form()):   #asking for data which broswer sent in Form 
   
    # Cheak JWT TOKEN 
    token = request.cookies.get("token")
    decode_value = jwt.decode(token,key = Secret_key,algorithms="HS256")
    username = decode_value.get("username")
   
    # removes the ammout from the balance and  +adds to balance if any account matches from the own list!
    try:    
        #1 --- Get the users id & lock the balance 
        cursor.execute("""SELECT a.balance, a.account_id
                                    FROM users as u
                                    JOIN accounts a ON u.user_id = a.user_id
                                    WHERE u.username = %s and a.account_number = %s
                                    FOR UPDATE""",(username,from_account))
        row = cursor.fetchone()
        balance,from_account_id = row 

        #**cheak balance 
        if balance < amount or amount < 0:
            db.rollback()
            return (template.TemplateResponse(request=request, name = "transfer.html", context= {"error" : "not enough money or Value error"}))



        #2 get the Dst user_id & lock the balance 
        cursor.execute("""SELECT u.user_id, a.account_id
                                        FROM users as u
                                        JOIN accounts a ON u.user_id = a.user_id
                                        WHERE a.account_number = %s 
                                        FOR UPDATE""",(to_account,))
        row = cursor.fetchone()
        balance,to_account_id = row 
        

        # Move the money 
        cursor.execute(""" UPDATE accounts SET balance = balance - %s WHERE account_number = %s""",
                        (amount,from_account,))


        cursor.execute(""" UPDATE accounts SET  balance = balance + %s WHERE account_number = %s""",
                        (amount,to_account,))
    
        
        #3 add to transections-table
        now = datetime.now()
        cursor.execute ("""INSERT INTO transections (created_at, from_acc_id, to_acc_id,ammount) 
                            VALUES (%s, %s, %s,%s)""", (now,from_account_id,to_account_id, amount))
        
        
        db.commit()
        return RedirectResponse("/transfer?success=Transfer successful !!", status_code=303)

    except Exception as e :
        db.rollback()
        print (f"Trasfer Failed {e}" )
        return(template.TemplateResponse(request=request, name = "transfer.html", context= {"error" : "Trasfer could not Succesfull ! "}))


    
 







@app.get("/transactions")
def transactions(request : Request):

    # Cheak JWT TOKEN 
    token = request.cookies.get("token")
    decode_value = jwt.decode(token,key = Secret_key,algorithms="HS256")
    username = decode_value.get("username")


    cursor.execute("""SELECT created_at,from_account,to_account,Direction,ammount
                    FROM transaction_history 
                    WHERE username = %s
                    ORDER BY created_at DESC """,(username,))

    transactions_data = []  
    for i in cursor.fetchall():
        transactions_data.append({"created_at": i[0],
                                  "from_account": i[1],
                                  "to_account": i[2],
                                  "Direction": i[3], 
                                  "ammount": i[4]})
        

    responce = template.TemplateResponse(request=request, name = "transactions.html", context={"transactions" : transactions_data})


    return responce



@app.post("/logout")
def logout():
    responce = RedirectResponse("/login", status_code=303)
    responce.delete_cookie("token")   # tell the browser to delete the "token" cookie 
    return responce


# here i will import the functions we created in our files 

# first lets import janus and tell it where its gonna find SWI-Prolog installed

import os 
os.environ.setdefault("SWI_HOME_DIR", r"C:\Program Files\swipl")
import janus_swi as janus 

import pandas as pd
import sys
from pathlib import Path # this is a class that would help us tell python where to import the file 

#here i will specify the path then import the function of the amount family

ICI = Path(__file__).resolve().parent.parent/"amount_detection" # here we specified to python the exact folder we want to import from we used some functions that i can explain 
sys.path.insert(0,str(ICI))   #here we told it to look exactly to the path we defined for it 
from amount import preparer_montant # here we imported it 

# now i will repeat the same procedure for the frequency family

ICI1 = Path(__file__).resolve().parent.parent/"frequency_detection" 
sys.path.insert(0,str(ICI1))
from frequency import preparer_frequence 

# now i will do the same procedure for the inconsistency family 

ICI2 = Path(__file__).resolve().parent.parent/"inconsistency_detection"
sys.path.insert(0,str(ICI2))
from inconsistency import preparer_incoherence

# now we have imported all the three functions that we would use 
# now after the functions are imported , we re gonna import the data the same way 

ICI3 = Path(__file__).resolve().parent.parent/"data"/"orders1.csv"


# now finaly we will put the facts in prolog 

# first we re gonna define a function that would make all the values and columns be written in prologs style 

def vers_prolog(colonne , valeur):
    
    #first for the columns that shouldnt be included

    if colonne == "est_fraude" or colonne == "type_fraude":
        return None 
    
    #second for the values that are not allocated

    elif pd.isna(valeur):
        return None

    # third for the columns that includes date  

    elif colonne == "date_commande" or colonne == "date_creation_compte":
        return  str(int(pd.Timestamp(valeur).timestamp()))

    # fourth for the columns that has boolean values

    elif valeur  == True and isinstance(valeur , bool):
        return "1"
    elif isinstance(valeur , bool) and valeur == False:
        return "0"

    # fifth for the columns that has numbers

    elif isinstance(valeur , (int , float)):
        return str(valeur)

    # finaly for the remaining types which are usualy just text 

    else :
        texte = str(valeur).replace("'" , "\\'")
        return f"'{texte}'"

# the function above helps us convert from python type of values into what prolog takes as values 



# here i wrap the whole engine in one function, so main.py and the dashboard can call it
# (nothing runs when this file is only imported)

def analyser():
    # we built the path for the file now we read it using pandas 

    df=pd.read_csv(ICI3)

    # now i will use our functions to add the columns we need for our rules 

    df = preparer_frequence(df)
    df = preparer_incoherence(df)
    df = preparer_montant(df)

    # now we will consult our rules for that to work we will build their pah and use consult on that path 

    pl_montant = Path(__file__).resolve().parent.parent/"amount_detection"/"amount_rules.pl"
    pl_frequence = Path(__file__).resolve().parent.parent/"frequency_detection"/"frequency_rules.pl"
    pl_incoherence = Path(__file__).resolve().parent.parent/"inconsistency_detection"/"inconsistency_rules.pl"

    # now that we have the paths all whats left is to sonsult them one by one 

    janus.consult(pl_montant.as_posix())
    janus.consult(pl_frequence.as_posix())
    janus.consult(pl_incoherence.as_posix())

    # now that prolog reads our files i will start by deleting all the existing orders in prolog just incase we reuse the programme that way we wont have them accumulating 

    janus.query_once("retractall(attr(_,_,_))") # this is how we send a query to prolog using janus 

    # now i will build a loop that will prepare the data we would feed into prolog later

    faits = [] # this would be the list of our facts that we re gonna use to store all the facts before sending them to prolog

    for ligne in df.to_dict(orient="records"): # what this does is turn our dataframe from a table into seperate dictionaries one per row using pandas 
        id_commande = ligne["id_commande"] # here we stored the id of the order in the variable 
        for colonne , valeur in ligne.items(): # here we used the items() function so we can have the columns and their values paired as couples
            text = vers_prolog(colonne , valeur) # here we used the function we developped earlier so we can unify all the columns into something prolog can understand
            if text is not None :
                faits.append(f"attr('{id_commande}',{colonne} ,{text})") # here we add the attr/3 we need to the list its in the form of (Id , colonne , value )

    # now that we have a list with all our facts ready to be inserted in prolog lets feed them 
    # we re gonna feed them using maplist which is a function that applies rules to every object in a list 

    #first we will turn all the facts into one long string that seperates each attr by a comma 

    liste_texte = ",".join(faits)

    #now lets send our facts to prolog 

    requete = f"maplist(assertz , [{liste_texte}])" # here i built our query
    janus.query_once(requete)# and here i sent it 

    # now we re finaly gonna apply our rules and get the results from prolog using findall

    risque = janus.query_once("findall([_A,_F,_P,_R] , risque(_A,_F,_P,_R) , N)")
    Risque_list = risque["N"]

    # now we did almost the whole engine part , whats left is combining answers and fixing how the data shows and we re gonna use pandas for that 

    rl = pd.DataFrame(Risque_list , columns=["id_commande", "Famille" ,"Points" , "Raison"])

    # now we will group each of points and reasons with their order id so an order can get all the reasons and points from all the families

    rl1 = rl.groupby("id_commande")["Points"].sum().reset_index()
    rl2 = rl.groupby("id_commande")["Raison"].apply(list).reset_index()

    # after getting the reasons and the points together with their order id , now i will merge them into our first dataframe 

    df = df.merge(rl1, on="id_commande", how="left")
    df = df.merge(rl2, on="id_commande", how="left")

    #now everything works , all whats left is the clean up 

    df["Points"] = df["Points"].fillna(0) # orders with no answer get a score of 0
    df["Raison"] = df["Raison"].apply(lambda r: r if isinstance(r, list) else []) # orders with no answers get an empty list of reasons 
    df["alerte"] = df["Points"] >= 40 # if an order has more than 40 points it becomes an alerte


    return df # the final table: every order with its Points, Raison and alerte


if __name__ == "__main__":
    df = analyser()
    print((df["Points"] > 0).sum())   # expected 208
    print(df["alerte"].sum())         # expected 115
    print(df["Points"].max())         # expected 90

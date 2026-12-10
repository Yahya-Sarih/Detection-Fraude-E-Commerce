:- encoding(utf8).
:- multifile risque/4, seuil/2, attr/3.
:- dynamic seuil/2, attr/3.

% here i will define the thresholds that i would need , i made them as facts , so if i want to change them i could modify just from here without having to touch the other facts that uses them 

seuil(montant_client_connus , 3).% here it defines how many orders a client has to have to be known
seuil(montant_facteur_mediane , 3). % here its how many times the usual amount for the rule to fire
seuil(montant_min_b , 1000). % here its the minimum amount to fire rule b


% here i will define rule c : unusual for the shop : amount > 95th percentile of all orders . points : 10

risque(Id , montant , 10 , Raison):-
  attr(Id , montant , M), % here i am pulling the value of the " montant" of the order
  attr(Id , montant_p95 , P_95),% here i am pulling the value of the top 5% of the amounts for that shop 
  M>P_95 , % here i am comparing both values
  format(string(Raison) , "montant de ~2f DH, supérieur au 95e percentile de la boutique (~2f DH)" , [M , P_95]).% if the amount of the purchase is in the top 5% it raises an alerte of 10 points and the raison is stocked 

% here i wil define rule d : big order from a new client : < 3 previous orders AND amount > 80th percentile of all orders . points : 30

risque(Id , montant , 30 , Raison):-
  attr(Id , montant , M), 
  attr(Id , montant_nb_precedentes , Nb_prec),% here i am pulling the number of orders that were made before this one 
  attr(Id , montant_p80 , P_80),% here i am pulling the value of the top 20% of the orders for the shop
  seuil(montant_client_connus , X),% here i am getting the value of the threshold that i need to define this rule
  X>Nb_prec , % here i am defining what a new client is ; the number of his previous orders is smaller than the threshold
  M>P_80 , % here i am testing if the amount of the order is in the top 20% of the orders of the shop
  format(string(Raison) , "nouveau client (~w commande(s) avant) : montant de ~2f DH, supérieur au 80e percentile (~2f DH)" , [Nb_prec , M , P_80]). % if the client is new , and the amount of the purchase is in the top 20% its raises an alert of 30 points and the raison is stocked 

% here i will define rule b : ≥ 3 previous orders AND amount ≥ 3 × the median of previous orders AND amount ≥ 1 000 DH . points : 40 

risque(Id , montant , 40 , Raison):-
  attr(Id , montant , M), 
  attr(Id , montant_nb_precedentes , Nb_prec),
  attr(Id , montant_mediane_precedente , Nb_med_prec), % here i pulled the  mediane of the amounts of previous orders of the client
  seuil(montant_client_connus , Cl_connu),
  seuil(montant_facteur_mediane , Mt_fac_med),% here i pulled the threshold defining how many times the mediane the amount becomes suspecious
  seuil(montant_min_b , Mt_min) , % here i pulled the threshold for the minimum amount for the rule b to fire
  Nb_prec >= Cl_connu , % here i am testing if the client is new or old
  M >= Nb_med_prec*Mt_fac_med , % here i am testing if the amount is greater than the factor * previous orders medianne 
  M >= Mt_min ,% here i am making sure that the amount is over the threshold
  X is M/Nb_med_prec , % here i am coutning how many times the amount is greater than the mediane
  format(string(Raison) , "montant de ~2f DH, soit ~1f fois la médiane habituelle de ce client (~2f DH)" , [M , X , Nb_med_prec]). % if the client is old , and the amount if greater X times the previous orders mediane , and the amount is more than the threshold , an alert of 40 points fires and the raison is stocked 
  

  
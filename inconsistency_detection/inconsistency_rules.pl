:- encoding(utf8).
:- multifile risque/4, seuil/2, attr/3.
:- dynamic seuil/2, attr/3.

%  Idée : une commande est incohérente quand ses informations ne vont
%  pas ensemble (pays, noms, email, âge du compte).

%  Entrée  : attr(IdCommande, Colonne, Valeur)   (lu, jamais écrit)
%  Sortie  : risque(IdCommande, incoherence, Points, Raison)
%  Jamais utilisés : est_fraude, type_fraude (ce sont les réponses).
%
%  Note : nom_carte et pays_carte représentent le titulaire et le pays
%  du moyen de paiement (carte, compte PayPal ou compte bancaire).
% =====================================================================


% ---- seuils (valeurs par défaut, modifiables par le dashboard) ----

% Un compte créé il y a moins de N jours est "trop récent"
seuil(incoherence_age_compte_jours, 3).

% Nombre de pays différents de la facturation à partir duquel
% la combinaison devient suspecte
seuil(incoherence_min_pays_differents, 2).


% ---- connaissances fixes (préfixées) ----

incoherence_domaine_jetable(tempmail).
incoherence_domaine_jetable(yopmail).
incoherence_domaine_jetable(mailinator).
incoherence_domaine_jetable('10minutemail').


% ---- helpers (préfixés) ----

% Pays comparés au pays de facturation, avec leur nom lisible
incoherence_colonne_pays(pays_livraison, livraison).
incoherence_colonne_pays(pays_ip, 'IP').
incoherence_colonne_pays(pays_carte, carte).

% Liste des pays (livraison, IP, carte) différents de la facturation
incoherence_pays_differents(Id, Differents) :-
    attr(Id, pays_facturation, PF),
    findall(Nom=P,
            ( incoherence_colonne_pays(Col, Nom),
              attr(Id, Col, P),
              P \== PF ),
            Differents).

% Transforme une date 'AAAA-MM-JJ' ou 'AAAA-MM-JJ HH:MM' en nombre de jours
incoherence_date_en_jours(Texte, Jours) :-
    sub_string(Texte, 0, 10, _, Date),
    split_string(Date, "-", "", [AS, MS, JS]),
    number_string(A, AS),
    number_string(M, MS),
    number_string(J, JS),
    date_time_stamp(date(A, M, J, 0, 0, 0, 0, -, -), Stamp),
    Jours is round(Stamp / 86400).

% Âge du compte (en jours) au moment de la commande
incoherence_age_compte(Id, Age) :-
    attr(Id, date_creation_compte, DC),
    attr(Id, date_commande, DO),
    incoherence_date_en_jours(DC, J1),
    incoherence_date_en_jours(DO, J2),
    Age is J2 - J1.

% Email qui contient un domaine jetable
incoherence_email_jetable(Id, Email, Domaine) :-
    attr(Id, email, Email),
    incoherence_domaine_jetable(Domaine),
    atom_string(Domaine, DS),
    sub_string(Email, _, _, _, DS),
    !.


% ---- règles ----

% Règle 1 : livraison dans un autre pays que la facturation (+10)
risque(Id, incoherence, 10, Raison) :-
    attr(Id, pays_facturation, PF),
    attr(Id, pays_livraison, PL),
    PL \== PF,
    format(string(Raison),
           "livraison en ~w alors que la facturation est en ~w", [PL, PF]).

% Règle 2 : connexion (IP) depuis un autre pays que la facturation (+10)
risque(Id, incoherence, 10, Raison) :-
    attr(Id, pays_facturation, PF),
    attr(Id, pays_ip, PIP),
    PIP \== PF,
    format(string(Raison),
           "connexion depuis ~w alors que la facturation est en ~w", [PIP, PF]).

% Règle 3 : moyen de paiement d'un autre pays que la facturation (+15)
risque(Id, incoherence, 15, Raison) :-
    attr(Id, pays_facturation, PF),
    attr(Id, pays_carte, PC),
    PC \== PF,
    format(string(Raison),
           "moyen de paiement de ~w alors que la facturation est en ~w", [PC, PF]).

% Règle 4 : le payeur n'est pas le titulaire du compte (+25)
risque(Id, incoherence, 25, Raison) :-
    attr(Id, nom_compte, NCompte),
    attr(Id, nom_carte, NCarte),
    NCompte \== NCarte,
    format(string(Raison),
           "payé au nom de ~w alors que le compte est au nom de ~w", [NCarte, NCompte]).

% Règle 5 : plusieurs pays différents en même temps (+30)
% Un seul pays différent s'explique souvent (cadeau, voyage) ;
% leur accumulation est un signe fort de fraude.
risque(Id, incoherence, 30, Raison) :-
    incoherence_pays_differents(Id, Differents),
    length(Differents, N),
    seuil(incoherence_min_pays_differents, Min),
    N >= Min,
    format(string(Raison),
           "~w pays différents de la facturation en même temps : ~w", [N, Differents]).

% Règle 6 : email d'un service d'adresses jetables (+10)
risque(Id, incoherence, 10, Raison) :-
    incoherence_email_jetable(Id, Email, Domaine),
    format(string(Raison), "email jetable (~w) : ~w", [Domaine, Email]).

% Règle 7 : compte créé juste avant la commande (+10)
risque(Id, incoherence, 10, Raison) :-
    incoherence_age_compte(Id, Age),
    seuil(incoherence_age_compte_jours, Max),
    Age < Max,
    format(string(Raison),
           "compte créé ~w jour(s) avant la commande", [Age]).

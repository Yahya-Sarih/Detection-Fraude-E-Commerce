
% ============================================================
% SYSTEME DE DETECTION DE FRAUDE E-COMMERCE
% Module : Detection des frequences
% Description : Detection des commandes suspectes par leur frequence
% ============================================================


% ------------------------------------------------------------
% 1. DECLARATIONS
% ------------------------------------------------------------

:- encoding(utf8).

:- multifile risque/4, seuil/2, attr/3.
:- dynamic seuil/2, attr/3.


% ------------------------------------------------------------
% 2. DEFINITION DES SEUILS PAR DEFAUT
% ------------------------------------------------------------

% Fenetre de temps : 10 minutes = 600 secondes
seuil(frequence_fenetre, 600).

% R1 : Nombre minimum de commandes en 10 minutes
seuil(frequence_min_commandes, 5).

% R2 : Intervalle maximum entre deux commandes consecutives
seuil(frequence_intervalle_rapide, 120).

% R2 : Nombre minimum de commandes consecutives
seuil(frequence_min_rapide, 3).

% R3 : Nombre minimum de moyens de paiement differents
seuil(frequence_min_methodes, 3).

% R4 : Nombre minimum d'appareils differents
seuil(frequence_min_appareils, 2).


% ------------------------------------------------------------
% 3. PREDICATS AUXILIAIRES
% ------------------------------------------------------------


% R1 : Compter le nombre de commandes passees par un client
% dans une fenetre de temps donnee.

frequence_compter_commandes(Client, DateDebut, Fenetre, Nombre) :-

    DateFin is DateDebut + Fenetre,

    findall(Commande,
        (
            attr(Commande, id_client, Client),
            attr(Commande, date_commande, Date),
            Date >= DateDebut,
            Date =< DateFin
        ),
        Liste),

    sort(Liste, Commandes),

    length(Commandes, Nombre).


% R2 : Extraire les dates des N premieres commandes
% d'une sequence de commandes consecutives.

frequence_extraire_sequence(0, _, []) :- !.

frequence_extraire_sequence(N, [Date-_|Reste], [Date|Dates]) :-

    N > 0,

    N1 is N - 1,

    frequence_extraire_sequence(N1, Reste, Dates).


% R2 : Verifier que chaque intervalle entre deux commandes
% consecutives est inferieur ou egal a la limite autorisee.

frequence_verifier_intervalles([], _).

frequence_verifier_intervalles([_], _).

frequence_verifier_intervalles([D1, D2|Reste], Limite) :-

    Intervalle is D2 - D1,

    Intervalle =< Limite,

    frequence_verifier_intervalles([D2|Reste], Limite).


% R2 : Verifier si une commande est le debut d'une sequence
% d'au moins N commandes consecutives.

frequence_rafale(Id, Client) :-

    attr(Id, id_client, Client),

    seuil(frequence_min_rapide, Minimum),

    seuil(frequence_intervalle_rapide, Limite),

    findall(Date-Commande,
        (
            attr(Commande, id_client, Client),
            attr(Commande, date_commande, Date)
        ),
        Liste),

    sort(Liste, Commandes),

    append(_, [Date-Id|Reste], Commandes),

    frequence_extraire_sequence(
        Minimum,
        [Date-Id|Reste],
        Dates
    ),

    frequence_verifier_intervalles(Dates, Limite).


% R3 : Compter le nombre de moyens de paiement differents
% utilises par un client dans une fenetre de temps donnee.

frequence_compter_methodes(Client, DateDebut, Fenetre, Nombre) :-

    DateFin is DateDebut + Fenetre,

    findall(Methode,
        (
            attr(Commande, id_client, Client),
            attr(Commande, date_commande, Date),
            attr(Commande, methode_paiement, Methode),
            Date >= DateDebut,
            Date =< DateFin
        ),
        Liste),

    sort(Liste, Methodes),

    length(Methodes, Nombre).


% R4 : Compter le nombre d'appareils differents
% utilises par un client dans une fenetre de temps donnee.

frequence_compter_appareils(Client, DateDebut, Fenetre, Nombre) :-

    DateFin is DateDebut + Fenetre,

    findall(Appareil,
        (
            attr(Commande, id_client, Client),
            attr(Commande, date_commande, Date),
            attr(Commande, id_appareil, Appareil),
            Date >= DateDebut,
            Date =< DateFin
        ),
        Liste),

    sort(Liste, Appareils),

    length(Appareils, Nombre).


% ------------------------------------------------------------
% 4. REGLES DE DETECTION DE FRAUDE
% ------------------------------------------------------------


% R1 : Frequence elevee de commandes
% 25 points
% Au moins 5 commandes passees en 10 minutes.

risque(Id, frequence, 25, Raison) :-

    attr(Id, id_client, Client),

    attr(Id, date_commande, Date),

    seuil(frequence_fenetre, Fenetre),

    seuil(frequence_min_commandes, Minimum),

    frequence_compter_commandes(
        Client,
        Date,
        Fenetre,
        Nombre
    ),

    Nombre >= Minimum,

    format(
        string(Raison),
        'Frequence elevee : ~w commandes en ~w secondes.',
        [Nombre, Fenetre]
    ).


% R2 : Commandes consecutives tres rapprochees
% 15 points
% Au moins 3 commandes consecutives avec un intervalle
% inferieur ou egal a 120 secondes entre chaque commande.

risque(Id, frequence, 15, Raison) :-

    attr(Id, id_client, Client),

    frequence_rafale(Id, Client),

    seuil(frequence_min_rapide, Minimum),

    seuil(frequence_intervalle_rapide, Limite),

    format(
        string(Raison),
        'Commandes rapprochees : au moins ~w commandes consecutives avec des intervalles inferieurs ou egaux a ~w secondes.',
        [Minimum, Limite]
    ).


% R3 : Utilisation de plusieurs moyens de paiement
% 5 points
% Au moins 3 moyens de paiement differents en 10 minutes.

risque(Id, frequence, 5, Raison) :-

    attr(Id, id_client, Client),

    attr(Id, date_commande, Date),

    seuil(frequence_fenetre, Fenetre),

    seuil(frequence_min_methodes, Minimum),

    frequence_compter_methodes(
        Client,
        Date,
        Fenetre,
        Nombre
    ),

    Nombre >= Minimum,

    format(
        string(Raison),
        'Moyens de paiement multiples : ~w moyens differents en ~w secondes.',
        [Nombre, Fenetre]
    ).


% R4 : Utilisation de plusieurs appareils
% 5 points
% Au moins 2 appareils differents en 10 minutes.

risque(Id, frequence, 5, Raison) :-

    attr(Id, id_client, Client),

    attr(Id, date_commande, Date),

    seuil(frequence_fenetre, Fenetre),

    seuil(frequence_min_appareils, Minimum),

    frequence_compter_appareils(
        Client,
        Date,
        Fenetre,
        Nombre
    ),

    Nombre >= Minimum,

    format(
        string(Raison),
        'Appareils multiples : ~w appareils differents en ~w secondes.',
        [Nombre, Fenetre]
    ).

